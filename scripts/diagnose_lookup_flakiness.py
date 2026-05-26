"""Diagnose lookup_gene / lookup_variant flakiness.

Why this exists: the Session C finalAB eval saw Phase-2 resolve fail with
7 consecutive HTTP 500s on lookup_gene + lookup_variant. The NCBI wrapper
already retries (4 attempts, exponential backoff, retries on 5xx) — so
either NCBI was 500-ing persistently, HGNC was the failing leg, or the
wrapper itself was broken. This script characterizes WHICH.

Probes (5 attempts each, spaced 0s/2s/10s/30s/60s):

  1. NCBI esearch (db=gene)    — for "HBB", "beta-globin"
  2. NCBI esummary (db=gene)   — for gene UID 3043
  3. NCBI esearch (db=clinvar) — for "HBB E6V"
  4. NCBI esummary (db=clinvar)— for top hits returned above
  5. HGNC fetch                — for "HBB"
  6. tools-deterministic       — POST /tools/lookup_gene + /lookup_variant
                                 (uses `docker compose exec` to hit the
                                 wrapper from inside the compose network)

Per probe, captures: HTTP status, latency, body excerpt on failure,
NCBI rate-limit headers when present.

Usage (must run inside .venv at repo root):

    .venv/bin/python scripts/diagnose_lookup_flakiness.py
    .venv/bin/python scripts/diagnose_lookup_flakiness.py --quick   # 1 attempt each
    .venv/bin/python scripts/diagnose_lookup_flakiness.py --no-wrapper  # skip docker exec leg
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx


# ──────────────────────────────────────────────────────────────────────
# Env loading — match the wrapper's behavior
# ──────────────────────────────────────────────────────────────────────


def _load_dotenv() -> None:
    """Minimal .env loader. Avoids requiring python-dotenv at script time."""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()

_NCBI_API_KEY = os.environ.get("NCBI_API_KEY", "")
_NCBI_TOOL = os.environ.get("NCBI_TOOL", "crispros-diagnostic")
_NCBI_EMAIL = os.environ.get("NCBI_EMAIL", "diagnostic@example.com")

if not _NCBI_API_KEY:
    print("WARNING: NCBI_API_KEY not set; probes will hit unauthenticated rate limits.")


# ──────────────────────────────────────────────────────────────────────
# Probe primitives
# ──────────────────────────────────────────────────────────────────────


@dataclass
class ProbeResult:
    label: str
    attempt: int
    status_code: int | None
    latency_ms: float
    error: str | None = None
    body_excerpt: str = ""
    headers_of_interest: dict[str, str] = field(default_factory=dict)


_INTERESTING_HEADERS = {
    "x-ratelimit-remaining",
    "x-ratelimit-limit",
    "retry-after",
    "server",
}


async def _http_probe(
    client: httpx.AsyncClient,
    label: str,
    attempt: int,
    method: str,
    url: str,
    *,
    params: dict[str, str | int] | None = None,
    json_body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> ProbeResult:
    start = time.perf_counter()
    try:
        resp = await client.request(
            method, url, params=params, json=json_body, headers=headers
        )
        latency_ms = (time.perf_counter() - start) * 1000
        excerpt = "" if resp.status_code < 400 else resp.text[:300]
        return ProbeResult(
            label=label,
            attempt=attempt,
            status_code=resp.status_code,
            latency_ms=latency_ms,
            body_excerpt=excerpt,
            headers_of_interest={
                k: v for k, v in resp.headers.items() if k.lower() in _INTERESTING_HEADERS
            },
        )
    except httpx.RequestError as exc:
        latency_ms = (time.perf_counter() - start) * 1000
        return ProbeResult(
            label=label,
            attempt=attempt,
            status_code=None,
            latency_ms=latency_ms,
            error=f"{type(exc).__name__}: {exc}",
        )


# ──────────────────────────────────────────────────────────────────────
# Specific probes
# ──────────────────────────────────────────────────────────────────────


_NCBI_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
_HGNC_BASE = "https://rest.genenames.org"


def _ncbi_auth() -> dict[str, str]:
    return {"api_key": _NCBI_API_KEY, "tool": _NCBI_TOOL, "email": _NCBI_EMAIL}


async def probe_ncbi_esearch_gene(
    client: httpx.AsyncClient, attempt: int, query: str
) -> ProbeResult:
    term = f"{query}[Sym] AND human[Organism]"
    return await _http_probe(
        client,
        label=f"NCBI esearch gene query={query!r}",
        attempt=attempt,
        method="GET",
        url=f"{_NCBI_BASE}/esearch.fcgi",
        params={"db": "gene", "term": term, "retmax": 1, "retmode": "json", **_ncbi_auth()},
    )


async def probe_ncbi_esummary_gene(
    client: httpx.AsyncClient, attempt: int, uid: str
) -> ProbeResult:
    return await _http_probe(
        client,
        label=f"NCBI esummary gene uid={uid}",
        attempt=attempt,
        method="GET",
        url=f"{_NCBI_BASE}/esummary.fcgi",
        params={"db": "gene", "id": uid, "retmode": "json", **_ncbi_auth()},
    )


async def probe_ncbi_esearch_clinvar(
    client: httpx.AsyncClient, attempt: int, query: str
) -> ProbeResult:
    return await _http_probe(
        client,
        label=f"NCBI esearch clinvar query={query!r}",
        attempt=attempt,
        method="GET",
        url=f"{_NCBI_BASE}/esearch.fcgi",
        params={"db": "clinvar", "term": query, "retmax": 5, "retmode": "json", **_ncbi_auth()},
    )


async def probe_hgnc_fetch(
    client: httpx.AsyncClient, attempt: int, symbol: str
) -> ProbeResult:
    return await _http_probe(
        client,
        label=f"HGNC fetch symbol={symbol}",
        attempt=attempt,
        method="GET",
        url=f"{_HGNC_BASE}/fetch/symbol/{symbol}",
        headers={"Accept": "application/json"},
    )


_WRAPPER_INLINE_SCRIPT = r"""
import os, sys, json, time, urllib.request, urllib.error
endpoint = sys.argv[1]
body = os.environ["PROBE_BODY"].encode()
req = urllib.request.Request(
    f"http://localhost:8002{endpoint}",
    data=body,
    headers={"content-type": "application/json"},
    method="POST",
)
t0 = time.perf_counter()
try:
    r = urllib.request.urlopen(req, timeout=60)
    print(json.dumps({
        "status": r.status,
        "ms": (time.perf_counter() - t0) * 1000,
        "body": r.read()[:300].decode("utf-8", "replace"),
    }))
except urllib.error.HTTPError as e:
    print(json.dumps({
        "status": e.code,
        "ms": (time.perf_counter() - t0) * 1000,
        "body": e.read()[:300].decode("utf-8", "replace"),
    }))
except Exception as e:
    print(json.dumps({
        "status": None,
        "ms": (time.perf_counter() - t0) * 1000,
        "error": f"{type(e).__name__}: {e}"[:300],
    }))
"""


def probe_wrapper_via_docker(
    label: str, endpoint: str, payload: dict[str, Any], attempt: int
) -> ProbeResult:
    """Hit tools-deterministic via `docker compose exec`. Synchronous.

    Body + script + endpoint all passed via env vars + argv (no stdin)
    so we don't fight with docker-exec stdin plumbing.
    """
    body_json = json.dumps(payload)
    cmd = [
        "docker", "compose", "exec", "-T",
        "-e", f"PROBE_SCRIPT={_WRAPPER_INLINE_SCRIPT}",
        "-e", f"PROBE_BODY={body_json}",
        "tools-deterministic",
        "sh", "-c",
        f'python -c "$PROBE_SCRIPT" "{endpoint}"',
    ]
    start = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=90
        )
        if proc.returncode != 0:
            return ProbeResult(
                label=label, attempt=attempt, status_code=None,
                latency_ms=(time.perf_counter() - start) * 1000,
                error=f"docker exec exit={proc.returncode}: {proc.stderr[:300]}",
            )
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        return ProbeResult(
            label=label, attempt=attempt,
            status_code=data.get("status"),
            latency_ms=float(data.get("ms", 0)),
            error=data.get("error"),
            body_excerpt=data.get("body", "")[:300] if data.get("status", 200) >= 400 else "",
        )
    except subprocess.TimeoutExpired:
        return ProbeResult(
            label=label, attempt=attempt, status_code=None,
            latency_ms=(time.perf_counter() - start) * 1000,
            error="docker exec TIMEOUT after 90s",
        )
    except Exception as exc:
        return ProbeResult(
            label=label, attempt=attempt, status_code=None,
            latency_ms=(time.perf_counter() - start) * 1000,
            error=f"{type(exc).__name__}: {exc}",
        )


# ──────────────────────────────────────────────────────────────────────
# Probe loop + report
# ──────────────────────────────────────────────────────────────────────


_SPACINGS_SECONDS = [0, 2, 10, 30, 60]


async def run_probe_series(
    probe_name: str,
    probe_fn: Any,
    client: httpx.AsyncClient,
    args: tuple,
    n_attempts: int,
) -> list[ProbeResult]:
    """Run probe_fn(client, attempt, *args) N times with _SPACINGS_SECONDS."""
    results: list[ProbeResult] = []
    for i in range(n_attempts):
        if i > 0:
            await asyncio.sleep(_SPACINGS_SECONDS[min(i, len(_SPACINGS_SECONDS) - 1)])
        result = await probe_fn(client, i, *args)
        results.append(result)
        _print_one(result)
    return results


def run_wrapper_probe_series(
    label: str, endpoint: str, payload: dict[str, Any], n_attempts: int
) -> list[ProbeResult]:
    results: list[ProbeResult] = []
    for i in range(n_attempts):
        if i > 0:
            time.sleep(_SPACINGS_SECONDS[min(i, len(_SPACINGS_SECONDS) - 1)])
        result = probe_wrapper_via_docker(label, endpoint, payload, i)
        results.append(result)
        _print_one(result)
    return results


def _print_one(r: ProbeResult) -> None:
    status_label = (
        "OK   " if r.status_code is not None and r.status_code < 400
        else (f"HTTP{r.status_code:>3}" if r.status_code is not None else "ERR  ")
    )
    suffix = ""
    if r.headers_of_interest:
        hdr = " ".join(f"{k}={v}" for k, v in r.headers_of_interest.items() if k != "server")
        if hdr:
            suffix += f"  [{hdr}]"
    if r.error:
        suffix += f"  err={r.error[:160]}"
    elif r.body_excerpt:
        suffix += f"  body={r.body_excerpt[:160]!r}"
    print(f"  [{r.attempt}] {status_label}  {r.latency_ms:>7.1f}ms  {r.label}{suffix}")


def summarize(results: list[ProbeResult], label: str) -> None:
    n = len(results)
    n_ok = sum(1 for r in results if r.status_code is not None and r.status_code < 400)
    n_fail = n - n_ok
    latencies = [r.latency_ms for r in results]
    p50 = statistics.median(latencies) if latencies else 0.0
    p_max = max(latencies) if latencies else 0.0
    status_hist: dict[str, int] = {}
    for r in results:
        key = str(r.status_code) if r.status_code is not None else "transport_err"
        status_hist[key] = status_hist.get(key, 0) + 1
    hist_str = ", ".join(f"{k}:{v}" for k, v in sorted(status_hist.items()))
    print(
        f"  {label:<50}  {n_ok}/{n} ok  "
        f"p50={p50:>6.0f}ms  max={p_max:>6.0f}ms  [{hist_str}]"
    )


async def main(args: argparse.Namespace) -> int:
    n_attempts = 1 if args.quick else 5

    print("=" * 78)
    print("PROBE PHASE 1 — Upstream APIs (direct, bypass wrapper)")
    print("=" * 78)

    upstream_results: dict[str, list[ProbeResult]] = {}

    async with httpx.AsyncClient(timeout=30.0) as client:
        # NCBI esearch + esummary for gene (mimics lookup_gene's call shape)
        print("\n— lookup_gene chain (HBB → uid → esummary → HGNC) —")
        upstream_results["esearch_gene_HBB"] = await run_probe_series(
            "esearch_gene_HBB", probe_ncbi_esearch_gene, client, ("HBB",), n_attempts
        )
        upstream_results["esearch_gene_betaglobin"] = await run_probe_series(
            "esearch_gene_betaglobin", probe_ncbi_esearch_gene, client, ("beta-globin",), n_attempts
        )
        upstream_results["esummary_gene_3043"] = await run_probe_series(
            "esummary_gene_3043", probe_ncbi_esummary_gene, client, ("3043",), n_attempts
        )
        upstream_results["hgnc_HBB"] = await run_probe_series(
            "hgnc_HBB", probe_hgnc_fetch, client, ("HBB",), n_attempts
        )

        # NCBI clinvar (mimics lookup_variant)
        print("\n— lookup_variant chain (HBB E6V → clinvar) —")
        upstream_results["esearch_clinvar_HBB_E6V"] = await run_probe_series(
            "esearch_clinvar_HBB_E6V", probe_ncbi_esearch_clinvar, client,
            ("HBB E6V",), n_attempts,
        )

        # Also try the case-B target while we're here.
        print("\n— case B targets (TTR) —")
        upstream_results["esearch_gene_TTR"] = await run_probe_series(
            "esearch_gene_TTR", probe_ncbi_esearch_gene, client, ("TTR",), n_attempts
        )
        upstream_results["hgnc_TTR"] = await run_probe_series(
            "hgnc_TTR", probe_hgnc_fetch, client, ("TTR",), n_attempts
        )

    wrapper_results: dict[str, list[ProbeResult]] = {}
    if not args.no_wrapper:
        print()
        print("=" * 78)
        print("PROBE PHASE 2 — Wrapper via tools-deterministic (docker exec)")
        print("=" * 78)

        print("\n— /tools/lookup_gene —")
        wrapper_results["wrap_gene_HBB"] = run_wrapper_probe_series(
            "wrap_gene_HBB", "/tools/lookup_gene", {"query": "HBB"}, n_attempts
        )
        wrapper_results["wrap_gene_betaglobin"] = run_wrapper_probe_series(
            "wrap_gene_betaglobin", "/tools/lookup_gene",
            {"query": "beta-globin"}, n_attempts,
        )
        wrapper_results["wrap_gene_3043"] = run_wrapper_probe_series(
            "wrap_gene_3043", "/tools/lookup_gene", {"query": "3043"}, n_attempts
        )

        print("\n— /tools/lookup_variant —")
        wrapper_results["wrap_variant_HBB_E6V"] = run_wrapper_probe_series(
            "wrap_variant_HBB_E6V", "/tools/lookup_variant",
            {"query": "HBB E6V"}, n_attempts,
        )

    print()
    print("=" * 78)
    print("SUMMARY")
    print("=" * 78)
    print("\nUpstream APIs:")
    for label, results in upstream_results.items():
        summarize(results, label)
    if wrapper_results:
        print("\nWrappers (tools-deterministic):")
        for label, results in wrapper_results.items():
            summarize(results, label)

    print()
    print("=" * 78)
    print("INTERPRETATION CHEAT-SHEET")
    print("=" * 78)
    print("""
  All upstream OK + wrapper OK     → flakiness is transient; recommend
                                     surfacing retry-with-backoff at
                                     wrapper edge OR more attempts in
                                     NCBIClient (currently _MAX_ATTEMPTS=3).
  All upstream OK + wrapper 5xx    → bug in tools-deterministic code path,
                                     not upstream. Read wrapper logs:
                                     `docker compose logs tools-deterministic --tail 200`
  Upstream 5xx mixed in            → upstream genuinely flaky during run;
                                     larger backoff / more attempts / cache.
  Upstream consistently 5xx        → NCBI / HGNC is down or rate-limiting;
                                     check `X-RateLimit-Remaining` and
                                     consider api_key rotation.
  HGNC fails but NCBI OK           → HGNC has NO retry in our code
                                     (services/tools-deterministic/hgnc_client.py).
                                     Add retry there.
  transport_err on upstream        → host network / DNS issue, NOT upstream.
""")

    any_failure = any(
        r.status_code is None or r.status_code >= 400
        for results in (*upstream_results.values(), *wrapper_results.values())
        for r in results
    )
    return 1 if any_failure else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--quick", action="store_true",
        help="One attempt per probe instead of 5 (faster, less diagnostic).",
    )
    parser.add_argument(
        "--no-wrapper", action="store_true",
        help="Skip the docker-exec wrapper probes (upstream-only).",
    )
    args = parser.parse_args()
    sys.exit(asyncio.run(main(args)))
