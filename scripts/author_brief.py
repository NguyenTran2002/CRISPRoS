"""CLI for authoring source briefs from `papers/` PDFs via the llm-gateway.

Usage::

    python -m scripts.author_brief --paper <paper-id>           # single
    python -m scripts.author_brief --subsystem delivery          # one subsystem
    python -m scripts.author_brief --all                         # full corpus
    python -m scripts.author_brief --paper <paper-id> --dry-run  # estimate only
    python -m scripts.author_brief --validate-existing           # schema sweep

By default, existing briefs are skipped; pass --no-skip-existing to overwrite.

Requires the llm-gateway service to be reachable. On the host this means
`docker compose up -d llm-gateway` first; the CLI defaults to
`http://localhost:8084` (override with the `LLM_GATEWAY_URL` env var).
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import datetime as _dt
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import httpx

from scripts.briefs_manifest import (
    PAPERS,
    PaperManifest,
    find_pdf_path,
    iter_brief_targets,
)
from shared import kimi_params
from shared.llm_client import (
    GatewayAttachment,
    GatewayError,
    GatewayMessage,
    chat,
    get_gateway_url,
)
from shared.prompts import (
    PROMPT_VERSION,
    build_prompt,
)
from shared.schemas.source_brief import (
    SourceBriefDocument,
    SourceBriefMetadata,
    Subsystem,
    count_citations,
    estimate_word_count,
    parse_markdown,
    render_markdown,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
PAPERS_ROOT = REPO_ROOT / "papers"
BRIEFS_ROOT = REPO_ROOT / "source-briefs"
EXTRACTION_LLM_ID = "moonshotai/kimi-k2.6"
DEFAULT_MAX_TOKENS = kimi_params.MAX_TOKENS

# Brief-authoring uses temp=0.95, NOT the Stage-5-runtime default of 1.0.
# Per the 2026-05-24 temperature-sweep experiment (5-brief strategy-taxonomy
# slice, 4 author rounds A/B1/B2/B3/B4 × 4 verifier rounds D1/D2/D21/D3/D4
# with independent F3 audits), temp=0.95 is the elbow that avoids both the
# temp=1.0 hallucination class (M3814/CTX001/PE5 fabrications, literal-sequence
# transcription typos, intra-brief mutation-name inconsistencies) AND the
# low-temp over-enumeration pathology. See `docs/brief-verification-methodology-v1.md`.
DEFAULT_AUTHOR_TEMPERATURE = 0.95

MIN_BRIEF_WORDS = 250  # short papers (9 pages) cap at ~540 words under 20%
MIN_CITATION_MARKERS = 8


@dataclass
class AuthorResult:
    paper_id: str
    subsystem: Subsystem
    status: str  # "ok" | "skipped" | "failed" | "validation-failed" | "dry-run"
    word_count: int = 0
    citations: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
    elapsed_s: float = 0.0
    error: str = ""

    def as_row(self) -> str:
        return (
            f"{self.status:<18} {self.subsystem.value:<18} "
            f"{self.paper_id:<55} "
            f"{self.word_count:>5}w {self.citations:>3}c "
            f"{self.tokens_in:>6}/{self.tokens_out:<5} "
            f"${self.cost_usd:7.4f}  {self.elapsed_s:>5.1f}s  {self.error}"
        )


def brief_path(
    paper_id: str,
    subsystem: Subsystem,
    *,
    output_dir: Path | None = None,
) -> Path:
    """Resolve the on-disk path for a brief.

    Default: `source-briefs/<subsystem>/<paper_id>.md` (the committed corpus).
    When `output_dir` is set, writes go to `<output_dir>/<paper_id>.md` (flat) —
    used by the Stage-5 Kimi-params A/B evaluation so re-author runs land in
    a scratch directory and never clobber the locked source corpus.
    """
    if output_dir is not None:
        return output_dir / f"{paper_id}.md"
    return BRIEFS_ROOT / subsystem.value / f"{paper_id}.md"


def _strip_stray_frontmatter(text: str) -> str:
    """LLM sometimes opens with `---\n...metadata...\n---\n`. Strip it."""
    stripped = text.lstrip()
    if stripped.startswith("---"):
        rest = stripped[3:].lstrip("\n")
        close = rest.find("\n---")
        if close >= 0:
            return rest[close + 4:].lstrip("\n")
    return text


def _strip_markdown_codeblock_wrapper(text: str) -> str:
    """LLM sometimes wraps the whole brief in ```markdown ... ```. Strip it."""
    stripped = text.strip()
    if stripped.startswith("```"):
        # find first newline, drop the opening fence
        nl = stripped.find("\n")
        if nl > 0:
            body = stripped[nl + 1:]
            if body.endswith("```"):
                return body[:-3].rstrip()
            if "\n```" in body:
                return body[: body.rindex("\n```")]
    return text


def _build_attachment(pdf_path: Path) -> GatewayAttachment:
    return GatewayAttachment(
        kind="pdf",
        media_type="application/pdf",
        filename=pdf_path.name,
        data_b64=base64.b64encode(pdf_path.read_bytes()).decode("ascii"),
    )


async def _author_one(
    paper_id: str,
    subsystem: Subsystem,
    *,
    skip_existing: bool = True,
    dry_run: bool = False,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    output_dir: Path | None = None,
    temperature: float = DEFAULT_AUTHOR_TEMPERATURE,
    top_p: float = kimi_params.TOP_P,
) -> AuthorResult:
    started = time.perf_counter()
    meta = PAPERS[paper_id]
    out_path = brief_path(paper_id, subsystem, output_dir=output_dir)

    if skip_existing and out_path.exists() and not dry_run:
        return AuthorResult(
            paper_id=paper_id, subsystem=subsystem, status="skipped",
            elapsed_s=time.perf_counter() - started,
        )

    pdf_path = find_pdf_path(paper_id, str(PAPERS_ROOT))
    if pdf_path is None:
        return AuthorResult(
            paper_id=paper_id, subsystem=subsystem, status="failed",
            error=f"PDF not found under {PAPERS_ROOT}",
            elapsed_s=time.perf_counter() - started,
        )

    pdf_p = Path(pdf_path)
    system_prompt, user_prompt = build_prompt(subsystem, meta)

    if dry_run:
        size_kb = pdf_p.stat().st_size / 1024
        return AuthorResult(
            paper_id=paper_id, subsystem=subsystem, status="dry-run",
            error=f"pdf={pdf_p.name} ({size_kb:.0f} kB), pages={meta.source_page_count}",
            elapsed_s=time.perf_counter() - started,
        )

    attachment = _build_attachment(pdf_p)
    msg = GatewayMessage(role="user", content=user_prompt, attachments=[attachment])

    try:
        resp = await chat(
            [msg],
            system=system_prompt,
            temperature=temperature,
            top_p=top_p,
            max_tokens=max_tokens,
            reasoning_enabled=False,
            conversation_id=f"brief:{paper_id}:{subsystem.value}",
            timeout=600.0,
        )
    except GatewayError as exc:
        return AuthorResult(
            paper_id=paper_id, subsystem=subsystem, status="failed",
            error=f"{exc.code}: {exc.detail[:120]}",
            elapsed_s=time.perf_counter() - started,
        )

    body = _strip_markdown_codeblock_wrapper(_strip_stray_frontmatter(resp.content))

    word_count = estimate_word_count(body)
    citations = count_citations(body)

    metadata = SourceBriefMetadata(
        paper_id=paper_id,
        subsystem=subsystem,
        source_title=meta.source_title,
        source_authors=meta.source_authors,
        source_year=meta.source_year,
        source_venue=meta.source_venue,
        source_doi=meta.source_doi,
        license_tier=meta.license_tier,
        extraction_date=_dt.date.today().isoformat(),
        extraction_llm_id=EXTRACTION_LLM_ID,
        prompt_version=PROMPT_VERSION,
        verified_by_human=False,
        word_count=word_count,
        source_page_count=meta.source_page_count,
        source_word_count_estimate=meta.source_page_count * 300,
    )
    doc = SourceBriefDocument(metadata=metadata, body_markdown=body)

    rendered = render_markdown(doc)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered)

    # Post-write validation.
    issues = []
    try:
        round_trip = parse_markdown(rendered)
        assert round_trip.metadata.paper_id == paper_id
    except Exception as exc:  # noqa: BLE001
        issues.append(f"round-trip failed: {exc}")
    if word_count < MIN_BRIEF_WORDS:
        issues.append(f"word_count {word_count} < {MIN_BRIEF_WORDS}")
    soft_cap = max(meta.source_page_count * 300 // 5, 2500)  # ≤20% of source
    if word_count > soft_cap:
        issues.append(f"word_count {word_count} > 20% soft cap {soft_cap}")
    if citations < MIN_CITATION_MARKERS:
        issues.append(f"citations {citations} < {MIN_CITATION_MARKERS}")

    status = "ok" if not issues else "validation-failed"
    return AuthorResult(
        paper_id=paper_id, subsystem=subsystem, status=status,
        word_count=word_count, citations=citations,
        tokens_in=resp.usage.prompt_tokens,
        tokens_out=resp.usage.completion_tokens,
        cost_usd=resp.usage.cost_usd,
        elapsed_s=time.perf_counter() - started,
        error="; ".join(issues),
    )


def _select_targets(args: argparse.Namespace) -> list[tuple[str, Subsystem]]:
    all_targets = iter_brief_targets()
    if args.all:
        return all_targets
    if args.subsystem:
        s = Subsystem(args.subsystem)
        return [(p, sub) for p, sub in all_targets if sub == s]
    if args.paper:
        if args.paper not in PAPERS:
            print(f"unknown paper_id: {args.paper}", file=sys.stderr)
            sys.exit(2)
        return [(p, sub) for p, sub in all_targets if p == args.paper]
    print("must pass one of --paper / --subsystem / --all", file=sys.stderr)
    sys.exit(2)


async def _preflight_gateway() -> None:
    url = f"{get_gateway_url()}/healthz"
    async with httpx.AsyncClient(timeout=5.0) as c:
        r = await c.get(url)
    if r.status_code != 200:
        raise SystemExit(f"gateway {url} returned {r.status_code}")


def validate_existing(verbose: bool = True) -> int:
    """Walk source-briefs/ and verify every brief parses + passes checks."""
    bad = 0
    for sub_dir in BRIEFS_ROOT.iterdir():
        if not sub_dir.is_dir():
            continue
        try:
            subsystem = Subsystem(sub_dir.name)
        except ValueError:
            continue
        for md in sorted(sub_dir.glob("*.md")):
            try:
                doc = parse_markdown(md.read_text())
            except Exception as exc:  # noqa: BLE001
                print(f"[fail] {md}: {exc}")
                bad += 1
                continue
            issues = []
            if doc.metadata.subsystem != subsystem:
                issues.append(f"subsystem mismatch ({doc.metadata.subsystem.value})")
            if doc.metadata.word_count < MIN_BRIEF_WORDS:
                issues.append(f"word_count {doc.metadata.word_count} < {MIN_BRIEF_WORDS}")
            cit = count_citations(doc.body_markdown)
            if cit < MIN_CITATION_MARKERS:
                issues.append(f"citations {cit} < {MIN_CITATION_MARKERS}")
            if issues:
                bad += 1
                print(f"[fail] {md}: {'; '.join(issues)}")
            elif verbose:
                print(f"[ok]   {md}  ({doc.metadata.word_count}w, {cit} cites)")
    return bad


async def _amain(args: argparse.Namespace) -> int:
    if args.validate_existing:
        return 0 if validate_existing() == 0 else 1

    targets = _select_targets(args)
    if not args.dry_run:
        try:
            await _preflight_gateway()
        except SystemExit as e:
            print(str(e), file=sys.stderr)
            return 3

    skip_existing = not args.no_skip_existing
    total_papers = len(targets)
    sem = asyncio.Semaphore(max(1, args.concurrency))
    output_dir: Path | None = None
    if args.output_dir:
        output_dir = Path(args.output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)

    async def _bounded(idx: int, paper_id: str, subsystem: Subsystem) -> AuthorResult:
        async with sem:
            print(f"[{idx}/{total_papers}] {paper_id} → {subsystem.value} ...", flush=True)
            r = await _author_one(
                paper_id, subsystem,
                skip_existing=skip_existing, dry_run=args.dry_run,
                max_tokens=args.max_tokens,
                output_dir=output_dir,
                temperature=args.temperature,
                top_p=args.top_p,
            )
            print(f"[{idx}/{total_papers}]   " + r.as_row(), flush=True)
            return r

    results: list[AuthorResult] = list(await asyncio.gather(*[
        _bounded(i, p, s) for i, (p, s) in enumerate(targets, 1)
    ]))

    print()
    print("=" * 80)
    print("Summary:")
    counters: dict[str, int] = {}
    for r in results:
        counters[r.status] = counters.get(r.status, 0) + 1
    total_cost = sum(r.cost_usd for r in results)
    print(f"  totals: {counters}, $ {total_cost:.4f}")
    if counters.get("failed") or counters.get("validation-failed"):
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    grp = ap.add_mutually_exclusive_group(required=False)
    grp.add_argument("--paper", help="paper_id (filename stem)")
    grp.add_argument(
        "--subsystem",
        choices=[s.value for s in Subsystem],
        help="author all briefs for one subsystem",
    )
    grp.add_argument("--all", action="store_true", help="author all briefs")
    ap.add_argument("--dry-run", action="store_true",
                    help="report what would be authored without calling gateway")
    ap.add_argument("--no-skip-existing", action="store_true",
                    help="overwrite existing briefs (default: skip)")
    ap.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    ap.add_argument("--validate-existing", action="store_true",
                    help="walk source-briefs/ and validate schema + checks")
    ap.add_argument("--concurrency", type=int, default=1,
                    help="parallel authoring (default 1; safe up to 4)")
    ap.add_argument("--output-dir", default=None,
                    help="write briefs to this flat dir instead of source-briefs/<subsystem>/. "
                         "Used by the Stage-5 Kimi-params A/B evaluation; do NOT use to "
                         "rewrite the committed corpus.")
    ap.add_argument("--temperature", type=float, default=DEFAULT_AUTHOR_TEMPERATURE,
                    help=f"Kimi K2.6 sampling temperature (default {DEFAULT_AUTHOR_TEMPERATURE}, "
                         "the empirically-best authoring value per the 2026-05-24 sweep; "
                         "see docs/brief-verification-methodology-v1.md). The Stage-5 runtime "
                         f"default in shared/kimi_params.py is {kimi_params.TEMPERATURE} per Kimi's "
                         "benchmark intent for inference tasks — do NOT use that here.")
    ap.add_argument("--top-p", type=float, default=kimi_params.TOP_P,
                    help=f"Kimi K2.6 nucleus sampling top_p (default {kimi_params.TOP_P}).")
    args = ap.parse_args(argv)

    # Defensive: if all three target flags are absent, allow --validate-existing
    # to dispatch standalone; otherwise _select_targets will exit(2).
    return asyncio.run(_amain(args))


if __name__ == "__main__":
    raise SystemExit(main())
