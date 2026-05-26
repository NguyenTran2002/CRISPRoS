"""Concurrency-stress probe for lookup_gene / lookup_variant.

The serial diagnostic confirmed upstream + wrapper are healthy at 1 req
at a time. This script answers the next question: does flakiness emerge
under parallel load — and at what fanout?

Fires N parallel `lookup_gene` calls (mix of HBB / beta-globin / 3043)
followed by N parallel `lookup_variant` calls, at increasing N levels:
  N = 1, 3, 5, 10, 20, 30, 50

For each level, reports:
  - success rate (HTTP 2xx)
  - status histogram (200 vs 4xx vs 5xx vs transport_err)
  - latency p50 / p95 / max
  - any error body excerpts (first 3 unique ones)
  - NCBI rate-limit header trail when visible

Two probe targets:
  (1) wrapper — hits tools-deterministic via host-mapped port (after we
      add a temporary host port mapping below; otherwise via docker exec)
  (2) upstream-direct — hits NCBI esearch / esummary directly to
      separate "wrapper degrades under load" from "NCBI throttles under
      load"

Runs upstream-direct test by default (no docker plumbing needed); pass
--with-wrapper to also stress the wrapper (slower; uses docker exec).

Usage (must run inside .venv at repo root):

    .venv/bin/python scripts/diagnose_lookup_concurrency.py
    .venv/bin/python scripts/diagnose_lookup_concurrency.py --with-wrapper
    .venv/bin/python scripts/diagnose_lookup_concurrency.py --levels 5,10,20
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
from typing import Any, Callable, Awaitable

import httpx


# ──────────────────────────────────────────────────────────────────────
# Env load
# ──────────────────────────────────────────────────────────────────────


def _load_dotenv() -> None:
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


_load_dotenv()

_NCBI_API_KEY = os.environ.get("NCBI_API_KEY", "")
_NCBI_TOOL = os.environ.get("NCBI_TOOL", "crispros-diagnostic")
_NCBI_EMAIL = os.environ.get("NCBI_EMAIL", "diagnostic@example.com")
_NCBI_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def _ncbi_auth() -> dict[str, str]:
    return {"api_key": _NCBI_API_KEY, "tool": _NCBI_TOOL, "email": _NCBI_EMAIL}


# ──────────────────────────────────────────────────────────────────────
# Probe result
# ──────────────────────────────────────────────────────────────────────


@dataclass
class Hit:
    status: int | None
    latency_ms: float
    error: str = ""
    body_excerpt: str = ""
    rate_remaining: str = ""


# ──────────────────────────────────────────────────────────────────────
# Upstream probes (direct NCBI)
# ──────────────────────────────────────────────────────────────────────


_GENE_QUERIES = ["HBB", "beta-globin", "TTR", "BCL11A", "HBG1"]
_CLINVAR_QUERIES = ["HBB E6V", "TTR V30M", "BCL11A", "HBG1", "HEXA"]


async def _ncbi_call(
    client: httpx.AsyncClient, endpoint: str, params: dict[str, str | int]
) -> Hit:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{_NCBI_BASE}{endpoint}", params=params)
        latency = (time.perf_counter() - start) * 1000
        excerpt = "" if resp.status_code < 400 else resp.text[:200]
        return Hit(
            status=resp.status_code,
            latency_ms=latency,
            body_excerpt=excerpt,
            rate_remaining=resp.headers.get("x-ratelimit-remaining", ""),
        )
    except httpx.RequestError as exc:
        return Hit(
            status=None,
            latency_ms=(time.perf_counter() - start) * 1000,
            error=f"{type(exc).__name__}: {str(exc)[:160]}",
        )


async def upstream_gene_chain(
    client: httpx.AsyncClient, query: str
) -> list[Hit]:
    """Mimic lookup_gene: esearch → esummary (no HGNC — that's a separate test)."""
    hits: list[Hit] = []
    term = f"{query}[Sym] AND human[Organism]" if not query.isdigit() else None
    if term is not None:
        h = await _ncbi_call(
            client, "/esearch.fcgi",
            {"db": "gene", "term": term, "retmax": 1, "retmode": "json", **_ncbi_auth()},
        )
        hits.append(h)
        if h.status != 200:
            return hits
        try:
            uid = h.body_excerpt and ""  # we didn't capture body; use known uid below
        except Exception:
            return hits
        uid = "3043" if query in ("HBB", "beta-globin") else "7276"  # fallback known UIDs
    else:
        uid = query
    h2 = await _ncbi_call(
        client, "/esummary.fcgi",
        {"db": "gene", "id": uid, "retmode": "json", **_ncbi_auth()},
    )
    hits.append(h2)
    return hits


async def upstream_variant_chain(
    client: httpx.AsyncClient, query: str
) -> list[Hit]:
    hits: list[Hit] = []
    h = await _ncbi_call(
        client, "/esearch.fcgi",
        {"db": "clinvar", "term": query, "retmax": 5, "retmode": "json", **_ncbi_auth()},
    )
    hits.append(h)
    return hits


# ──────────────────────────────────────────────────────────────────────
# Wrapper probe via docker exec (synchronous; parallelized w/ threads)
# ──────────────────────────────────────────────────────────────────────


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
    print(json.dumps({"status": r.status, "ms": (time.perf_counter()-t0)*1000,
                      "body": r.read()[:200].decode("utf-8","replace")}))
except urllib.error.HTTPError as e:
    print(json.dumps({"status": e.code, "ms": (time.perf_counter()-t0)*1000,
                      "body": e.read()[:200].decode("utf-8","replace")}))
except Exception as e:
    print(json.dumps({"status": None, "ms": (time.perf_counter()-t0)*1000,
                      "error": f"{type(e).__name__}: {e}"[:200]}))
"""


def wrapper_call(endpoint: str, payload: dict[str, Any]) -> Hit:
    body_json = json.dumps(payload)
    cmd = [
        "docker", "compose", "exec", "-T",
        "-e", f"PROBE_SCRIPT={_WRAPPER_INLINE_SCRIPT}",
        "-e", f"PROBE_BODY={body_json}",
        "tools-deterministic",
        "sh", "-c", f'python -c "$PROBE_SCRIPT" "{endpoint}"',
    ]
    start = time.perf_counter()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if proc.returncode != 0:
            return Hit(status=None, latency_ms=(time.perf_counter()-start)*1000,
                       error=f"docker exec exit={proc.returncode}: {proc.stderr[:160]}")
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        return Hit(
            status=data.get("status"),
            latency_ms=float(data.get("ms", 0)),
            error=data.get("error", ""),
            body_excerpt=data.get("body", "")[:200] if (data.get("status") or 200) >= 400 else "",
        )
    except subprocess.TimeoutExpired:
        return Hit(status=None, latency_ms=(time.perf_counter()-start)*1000,
                   error="docker exec TIMEOUT after 90s")
    except Exception as exc:
        return Hit(status=None, latency_ms=(time.perf_counter()-start)*1000,
                   error=f"{type(exc).__name__}: {exc}")


# ──────────────────────────────────────────────────────────────────────
# Concurrent level runners
# ──────────────────────────────────────────────────────────────────────


async def run_upstream_level(level: int) -> dict[str, list[Hit]]:
    """Fire `level` parallel gene + `level` parallel variant calls."""
    results: dict[str, list[Hit]] = {"gene": [], "variant": []}
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Gene chain
        gene_tasks = [
            upstream_gene_chain(client, _GENE_QUERIES[i % len(_GENE_QUERIES)])
            for i in range(level)
        ]
        gene_chains = await asyncio.gather(*gene_tasks)
        for chain in gene_chains:
            results["gene"].extend(chain)
        # Variant chain
        variant_tasks = [
            upstream_variant_chain(client, _CLINVAR_QUERIES[i % len(_CLINVAR_QUERIES)])
            for i in range(level)
        ]
        variant_chains = await asyncio.gather(*variant_tasks)
        for chain in variant_chains:
            results["variant"].extend(chain)
    return results


def run_wrapper_level(level: int) -> dict[str, list[Hit]]:
    """Fire `level` parallel /lookup_gene + /lookup_variant via threads
    (docker exec is sync)."""
    import concurrent.futures
    results: dict[str, list[Hit]] = {"gene": [], "variant": []}
    with concurrent.futures.ThreadPoolExecutor(max_workers=level * 2) as ex:
        gene_futs = [
            ex.submit(wrapper_call, "/tools/lookup_gene",
                      {"query": _GENE_QUERIES[i % len(_GENE_QUERIES)]})
            for i in range(level)
        ]
        var_futs = [
            ex.submit(wrapper_call, "/tools/lookup_variant",
                      {"query": _CLINVAR_QUERIES[i % len(_CLINVAR_QUERIES)]})
            for i in range(level)
        ]
        for f in concurrent.futures.as_completed(gene_futs):
            results["gene"].append(f.result())
        for f in concurrent.futures.as_completed(var_futs):
            results["variant"].append(f.result())
    return results


# ──────────────────────────────────────────────────────────────────────
# Report
# ──────────────────────────────────────────────────────────────────────


def summarize(label: str, hits: list[Hit]) -> str:
    n = len(hits)
    n_ok = sum(1 for h in hits if h.status is not None and h.status < 400)
    n_429 = sum(1 for h in hits if h.status == 429)
    n_5xx = sum(1 for h in hits if h.status is not None and h.status >= 500)
    n_4xx_other = sum(1 for h in hits if h.status is not None and 400 <= h.status < 500 and h.status != 429)
    n_trans = sum(1 for h in hits if h.status is None)
    latencies = [h.latency_ms for h in hits]
    p50 = statistics.median(latencies) if latencies else 0.0
    p95 = (
        statistics.quantiles(latencies, n=20)[18]
        if len(latencies) >= 20
        else max(latencies) if latencies else 0.0
    )
    p_max = max(latencies) if latencies else 0.0
    rates = sorted({h.rate_remaining for h in hits if h.rate_remaining})
    rate_str = f" rate_remaining_seen={rates}" if rates else ""
    return (
        f"  {label:<32}  n={n:>3}  ok={n_ok:>3}  "
        f"429={n_429}  5xx={n_5xx}  4xx_other={n_4xx_other}  trans_err={n_trans}  "
        f"p50={p50:>6.0f}ms  p95={p95:>6.0f}ms  max={p_max:>6.0f}ms{rate_str}"
    )


def show_error_samples(hits: list[Hit], n_samples: int = 3) -> None:
    bad = [h for h in hits if h.status is None or h.status >= 400]
    if not bad:
        return
    unique: list[str] = []
    for h in bad:
        sig = f"[status={h.status}] {h.error or h.body_excerpt}"[:300]
        if sig not in unique:
            unique.append(sig)
            if len(unique) >= n_samples:
                break
    for s in unique:
        print(f"    error sample: {s}")


async def main(args: argparse.Namespace) -> int:
    levels = [int(x) for x in args.levels.split(",")]

    print("=" * 78)
    print("CONCURRENCY STRESS — Upstream NCBI direct")
    print("=" * 78)
    print(f"Levels (parallel requests per tool kind): {levels}")
    print()

    upstream_summary: list[str] = []
    for level in levels:
        print(f"→ level={level}: firing {level} gene chains + {level} variant chains in parallel...")
        t0 = time.perf_counter()
        results = await run_upstream_level(level)
        wall = time.perf_counter() - t0
        gene_line = summarize(f"L={level} upstream/gene", results["gene"])
        var_line = summarize(f"L={level} upstream/variant", results["variant"])
        print(f"  wall={wall:.2f}s")
        print(gene_line)
        show_error_samples(results["gene"])
        print(var_line)
        show_error_samples(results["variant"])
        upstream_summary.append(gene_line)
        upstream_summary.append(var_line)
        if level < max(levels):
            await asyncio.sleep(2)  # brief breather between levels

    wrapper_summary: list[str] = []
    if args.with_wrapper:
        print()
        print("=" * 78)
        print("CONCURRENCY STRESS — Wrapper (tools-deterministic)")
        print("=" * 78)
        print()
        for level in levels:
            print(f"→ level={level}: firing {level} /lookup_gene + {level} /lookup_variant in parallel...")
            t0 = time.perf_counter()
            results = run_wrapper_level(level)
            wall = time.perf_counter() - t0
            gene_line = summarize(f"L={level} wrap/gene", results["gene"])
            var_line = summarize(f"L={level} wrap/variant", results["variant"])
            print(f"  wall={wall:.2f}s")
            print(gene_line)
            show_error_samples(results["gene"])
            print(var_line)
            show_error_samples(results["variant"])
            wrapper_summary.append(gene_line)
            wrapper_summary.append(var_line)
            if level < max(levels):
                time.sleep(2)

    print()
    print("=" * 78)
    print("FINAL SUMMARY")
    print("=" * 78)
    print()
    print("Upstream:")
    for line in upstream_summary:
        print(line)
    if wrapper_summary:
        print("\nWrapper:")
        for line in wrapper_summary:
            print(line)

    print()
    print("=" * 78)
    print("INTERPRETATION")
    print("=" * 78)
    print("""
  ok rate stable across levels       → flakiness is NOT a parallel-load
                                       issue. Eval-window 500s were
                                       transient upstream weather.
  ok rate drops at high level        → real concurrency limit. Look at
                                       which status: 429 = NCBI throttle
                                       (api-key budget exceeded); 5xx =
                                       NCBI overload / wrapper internal;
                                       trans_err = TCP/conn-pool exhaust.
  429 appears                        → NCBI is rate-limiting. With api_key
                                       limit is 10/sec — at level=10+ if
                                       all calls launch in <1s, we hit it.
                                       Wrapper's NCBIClient semaphore=10
                                       limits in-flight, not per-second.
  upstream stable but wrapper fails  → bug in our wrapper under load
                                       (connection pool, asyncio
                                       limit, etc.); not NCBI's fault.
""")
    any_fail = False  # informational; always exit 0 unless an exception bubbled
    return 0 if not any_fail else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--with-wrapper", action="store_true",
        help="Also stress the tools-deterministic wrapper via docker exec (slower).",
    )
    parser.add_argument(
        "--levels", default="1,3,5,10,20,30",
        help="Comma-separated parallelism levels to test (default: 1,3,5,10,20,30).",
    )
    args = parser.parse_args()
    sys.exit(asyncio.run(main(args)))
