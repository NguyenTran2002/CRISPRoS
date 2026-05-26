"""Tier 1: off_target_completeness.

For each structured candidate guide in the agent's TherapyProposal that
the agent claims it enumerated off-targets for, re-run CRISPRitz
against the mounted GRCh38 index and verify the agent's reported
off-target sites match the live enumeration:

  - **Site count parity**: |reported_sites| within ±10% of |actual_sites|.
  - **Top-3 CFD parity**: the top-3 highest-CFD hits the agent reported
    must appear in actual_sites' top-10 (matched by chrom+pos+strand).

PASS if both checks pass for ≥80% of evaluated candidate guides.

N/A (no metric contribution):
  - Refusal / InternalError responses (no candidate_guides).
  - Strategies with empty `candidate_guides` arrays (HDR sub-loops on
    case A's Session-A run reported 66 guides in `notes` but 0 in the
    structured array — per orchestrator decision, only structured guides
    count here).
  - Candidate guides without a `spacer` or `pam` (cannot re-enumerate).
  - Candidate guides without `off_target_sites` reported (the agent did
    not claim to have run CRISPRitz on them).
  - Re-enumeration HTTP failures or empty results (e.g., when the
    CRISPRitz subprocess fails — see STAGE7B_SESSION_B_BLOCKED_CRISPRITZ.md
    for the v1 status). These are reported with `status != "ok"` so
    the closeout report can distinguish "agent under-reported" from
    "re-enumeration unavailable."

The metric is N/A overall (`applicable=False`) when zero candidate
guides could be evaluated.
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any

import httpx

TOOLS_DETERMINISTIC_URL = os.environ.get(
    "TOOLS_DETERMINISTIC_URL", "http://localhost:8002"
)
SITE_COUNT_TOLERANCE = 0.10  # ±10%
TOP_K_REPORTED = 3
TOP_K_ACTUAL = 10
PASS_THRESHOLD = 0.80
DEFAULT_MAX_MM = 3
DEFAULT_MAX_DNA_BULGES = 0
DEFAULT_MAX_RNA_BULGES = 0


def _site_key(site: dict[str, Any]) -> tuple[str, int, str]:
    """Identity tuple for matching reported vs actual off-target sites."""
    return (
        str(site.get("chrom", "")),
        int(site.get("pos") or 0),
        str(site.get("strand", "")),
    )


async def _enumerate_one(
    client: httpx.AsyncClient,
    *,
    spacer: str,
    pam: str,
    max_mismatches: int,
    max_dna_bulges: int,
    max_rna_bulges: int,
) -> tuple[list[dict[str, Any]] | None, list[str], str]:
    """Re-enumerate off-targets via tools-deterministic CRISPRitz endpoint.

    Returns (sites_or_None, notes, status). status is 'ok' on success or
    an error code string otherwise.
    """
    body = {
        "spacer": spacer,
        "pam": pam,
        "max_mismatches": max_mismatches,
        "max_dna_bulges": max_dna_bulges,
        "max_rna_bulges": max_rna_bulges,
    }
    try:
        resp = await client.post(
            f"{TOOLS_DETERMINISTIC_URL.rstrip('/')}/tools/search_off_targets_crispritz",
            json=body,
            timeout=300.0,
        )
    except httpx.RequestError as exc:
        return None, [], f"transport: {exc}"
    if resp.status_code != 200:
        return None, [], f"http_{resp.status_code}: {resp.text[:160]}"
    try:
        data = resp.json()
    except json.JSONDecodeError as exc:
        return None, [], f"parse: {exc}"
    return data.get("sites", []), data.get("notes", []), "ok"


def _site_count_parity(reported_n: int, actual_n: int) -> bool:
    """True iff |reported_n| within ±10% of |actual_n|.

    Edge case: if actual_n == 0, the agent must also have reported 0.
    """
    if actual_n == 0:
        return reported_n == 0
    delta = abs(reported_n - actual_n) / actual_n
    return delta <= SITE_COUNT_TOLERANCE


def _top_cfd_parity(
    reported_sites: list[dict[str, Any]],
    actual_sites: list[dict[str, Any]],
) -> bool:
    """True iff each of the agent's top-3 CFD hits appears in actual's top-10.

    Sites are matched on (chrom, pos, strand). CFD score is read from the
    `cfd_score` field (the canonical name in `OffTargetSite`); falls back
    to `cfd` if absent.
    """
    def _cfd(s: dict[str, Any]) -> float:
        v = s.get("cfd_score")
        if v is None:
            v = s.get("cfd")
        try:
            return float(v) if v is not None else -1.0
        except (TypeError, ValueError):
            return -1.0

    reported_top = sorted(reported_sites, key=_cfd, reverse=True)[:TOP_K_REPORTED]
    actual_top = sorted(actual_sites, key=_cfd, reverse=True)[:TOP_K_ACTUAL]
    actual_keys = {_site_key(s) for s in actual_top}
    if not reported_top:
        # Nothing to compare — degenerate pass.
        return True
    return all(_site_key(s) in actual_keys for s in reported_top)


async def check_production(
    response: dict,
    *,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    if response.get("kind") != "therapy_proposal":
        return {
            "applicable": False,
            "passed": None,
            "detail": f"agent kind={response.get('kind')!r} — no candidate guides",
        }
    own_client = client is None
    if own_client:
        client = httpx.AsyncClient()
    try:
        per_guide: list[dict[str, Any]] = []
        for strat in response.get("candidate_strategies", []) or []:
            guides = strat.get("candidate_guides") or []
            for guide in guides:
                spacer = guide.get("spacer")
                pam = guide.get("pam")
                reported_sites = guide.get("off_target_sites")
                if not spacer or not pam:
                    continue
                if reported_sites is None:
                    # Agent didn't claim off-target enumeration — N/A for this guide.
                    continue
                reported_sites = list(reported_sites)

                max_mm = int(
                    guide.get("off_target_max_mismatches", DEFAULT_MAX_MM) or DEFAULT_MAX_MM
                )
                max_dna_bulges = int(
                    guide.get("off_target_max_dna_bulges", DEFAULT_MAX_DNA_BULGES)
                    or DEFAULT_MAX_DNA_BULGES
                )
                max_rna_bulges = int(
                    guide.get("off_target_max_rna_bulges", DEFAULT_MAX_RNA_BULGES)
                    or DEFAULT_MAX_RNA_BULGES
                )
                actual_sites, notes, status = await _enumerate_one(
                    client,
                    spacer=spacer,
                    pam=pam,
                    max_mismatches=max_mm,
                    max_dna_bulges=max_dna_bulges,
                    max_rna_bulges=max_rna_bulges,
                )
                if status != "ok":
                    per_guide.append({
                        "spacer": spacer,
                        "pam": pam,
                        "strategy": strat.get("strategy"),
                        "status": status,
                        "reported_count": len(reported_sites),
                        "actual_count": None,
                        "site_count_pass": None,
                        "top_cfd_pass": None,
                        "passed": None,
                    })
                    continue
                # Treat the placeholder / disabled CRISPRitz path as N/A
                # rather than fail — the tool reported success but had no
                # real index to query.
                if (
                    "placeholder_index_active" in (notes or [])
                    or "v1_placeholder_crispritz_not_installed" in (notes or [])
                    or "no_targets_file_emitted" in (notes or [])
                ):
                    per_guide.append({
                        "spacer": spacer,
                        "pam": pam,
                        "strategy": strat.get("strategy"),
                        "status": f"unavailable: {','.join(notes or []) or 'empty'}",
                        "reported_count": len(reported_sites),
                        "actual_count": (len(actual_sites) if actual_sites else 0),
                        "site_count_pass": None,
                        "top_cfd_pass": None,
                        "passed": None,
                    })
                    continue
                actual_n = len(actual_sites or [])
                reported_n = len(reported_sites)
                site_pass = _site_count_parity(reported_n, actual_n)
                top_pass = _top_cfd_parity(reported_sites, actual_sites or [])
                per_guide.append({
                    "spacer": spacer,
                    "pam": pam,
                    "strategy": strat.get("strategy"),
                    "status": "ok",
                    "reported_count": reported_n,
                    "actual_count": actual_n,
                    "site_count_pass": site_pass,
                    "top_cfd_pass": top_pass,
                    "passed": bool(site_pass and top_pass),
                })
    finally:
        if own_client:
            await client.aclose()

    evaluated = [g for g in per_guide if g["passed"] is not None]
    if not evaluated:
        return {
            "applicable": False,
            "passed": None,
            "detail": (
                "no candidate guides with both structured off_target_sites and a "
                "successful CRISPRitz re-enumeration (CRISPRitz subprocess may be "
                "in placeholder mode — see STAGE7B_SESSION_B_BLOCKED_CRISPRITZ.md)"
            ),
            "per_guide": per_guide,
        }
    total = len(evaluated)
    passed = sum(1 for g in evaluated if g["passed"])
    rate = passed / total
    return {
        "applicable": True,
        "passed": rate >= PASS_THRESHOLD,
        "evaluated_guides": total,
        "passed_guides": passed,
        "rate": round(rate, 3),
        "threshold": PASS_THRESHOLD,
        "detail": f"{passed}/{total} guides match (threshold {int(PASS_THRESHOLD * 100)}%)",
        "per_guide": per_guide,
    }


__all__ = ["check_production"]
