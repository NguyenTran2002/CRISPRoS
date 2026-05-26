"""Tests for the scripts.author_brief CLI with the gateway mocked.

Drives `_author_one` directly (one paper) and `main()` for the --dry-run +
--validate-existing + --paper paths. Real `chat()` is patched with AsyncMock.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from scripts import author_brief
from scripts.briefs_manifest import PAPERS
from shared.llm_client import GatewayError, GatewayResponse, GatewayUsage
from shared.schemas.source_brief import Subsystem, parse_markdown


def _ok_response(body: str) -> GatewayResponse:
    return GatewayResponse(
        model="moonshotai/kimi-k2.6",
        content=body,
        reasoning_content="",
        usage=GatewayUsage(
            prompt_tokens=200, completion_tokens=600, total_tokens=800,
            cached_tokens=0, reasoning_tokens=0, cost_usd=0.0024,
        ),
    )


_GOOD_BODY = """\
## Bibliographic

Frangoul H, Locatelli F, Sharma A, et al. *NEJM* 2024 (p. 1641). DOI:
10.1056/NEJMoa2309676. Pivotal phase-3 trial of exa-cel/Casgevy for SCD.

## Atomic Claims

- Exa-cel uses CRISPR-Cas9 to disrupt the BCL11A erythroid enhancer at
  the +58 site (Fig. 1, p. 1642).
- 28/29 evaluable patients achieved zero severe VOCs for ≥12 months
  (Fig. 2, p. 1645).
- Median fetal hemoglobin rose from baseline 9.1% to 43.2% at month 6
  (Table 2, p. 1646).
- Two patients experienced grade ≥3 hepatic veno-occlusive disease
  considered related to busulfan conditioning (§Safety, p. 1647).
- FDA approval Dec 8 2023 (§Discussion, p. 1648).
- EMA conditional marketing authorisation Feb 9 2024 (§Discussion, p. 1648).
- Trial registered as NCT03745287 (§Methods, p. 1649).

## Trial-Status Reorganization

Program identity. exa-cel/Casgevy is the Vertex + CRISPR Therapeutics
ex-vivo autologous CD34+ HSC product. Phase-3 CLIMB SCD-121 ran to its
primary endpoint with positive readout (Table 1, p. 1644).

Efficacy. The trial primary endpoint (≥12 months free of severe VOCs)
was met in 96.6% of evaluable patients (Fig. 2, p. 1645), with sustained
HbF induction (Table 2, p. 1646).

Safety. Grade ≥3 adverse events were dominated by busulfan-related
toxicities, consistent with the conditioning regimen rather than the
edit itself (§Safety, p. 1647).

Regulatory standing. FDA approval Dec 2023, EMA Feb 2024
(§Discussion, p. 1648). Pediatric extension trial in progress (Table 3,
p. 1649).

## Analytical Notes

- Editorial: This is the pivotal trial supporting FDA approval of
  Casgevy for SCD.
- Editorial: Compare to Locatelli 2024 (TDT indication, same product).
- Editorial: Distinguish from reni-cel (Hanna 2026) and risto-cel
  (Gupta 2026), which use different editors against overlapping
  HBG-promoter targets.
"""


async def test_author_one_happy_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(author_brief, "BRIEFS_ROOT", tmp_path)
    monkeypatch.setattr(author_brief, "PAPERS_ROOT", Path("papers"))

    async def fake_chat(messages, **kwargs):  # noqa: ARG001
        return _ok_response(_GOOD_BODY)

    with patch.object(author_brief, "chat", AsyncMock(side_effect=fake_chat)):
        result = await author_brief._author_one(
            "frangoul-2024-exa-cel-severe-scd",
            Subsystem.CLINICAL_PIPELINE,
        )
    assert result.status == "ok", result.error
    out = tmp_path / "clinical-pipeline" / "frangoul-2024-exa-cel-severe-scd.md"
    assert out.exists()
    parsed = parse_markdown(out.read_text())
    assert parsed.metadata.paper_id == "frangoul-2024-exa-cel-severe-scd"
    assert parsed.metadata.verified_by_human is False
    assert parsed.metadata.extraction_llm_id == "moonshotai/kimi-k2.6"
    assert parsed.metadata.prompt_version == "v3.1"
    assert "## Bibliographic" in parsed.body_markdown
    assert result.tokens_in == 200
    assert result.tokens_out == 600
    assert result.citations >= 8


async def test_author_one_skip_existing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(author_brief, "BRIEFS_ROOT", tmp_path)
    out = tmp_path / "clinical-pipeline" / "gori-2026-pm359-prime-editing-p47phox-cgd.md"
    out.parent.mkdir(parents=True)
    out.write_text("pre-existing\n")

    fake = AsyncMock()
    with patch.object(author_brief, "chat", fake):
        r = await author_brief._author_one(
            "gori-2026-pm359-prime-editing-p47phox-cgd",
            Subsystem.CLINICAL_PIPELINE,
            skip_existing=True,
        )
    assert r.status == "skipped"
    assert fake.await_count == 0


async def test_author_one_gateway_error_returns_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(author_brief, "BRIEFS_ROOT", tmp_path)
    err = GatewayError("RATE_LIMIT", status=429, detail="slow down")
    with patch.object(author_brief, "chat", AsyncMock(side_effect=err)):
        r = await author_brief._author_one(
            "gori-2026-pm359-prime-editing-p47phox-cgd",
            Subsystem.CLINICAL_PIPELINE,
        )
    assert r.status == "failed"
    assert "RATE_LIMIT" in r.error


async def test_author_one_validation_failed_on_thin_brief(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(author_brief, "BRIEFS_ROOT", tmp_path)
    thin = "## Bibliographic\n\nA paper. (p. 1).\n\n## Atomic Claims\n\n- one (p. 1).\n"
    with patch.object(author_brief, "chat", AsyncMock(return_value=_ok_response(thin))):
        r = await author_brief._author_one(
            "gori-2026-pm359-prime-editing-p47phox-cgd",
            Subsystem.CLINICAL_PIPELINE,
        )
    assert r.status == "validation-failed"
    assert "word_count" in r.error or "citations" in r.error


async def test_author_one_strips_stray_frontmatter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If the LLM emits its own YAML frontmatter, we strip it before saving."""
    monkeypatch.setattr(author_brief, "BRIEFS_ROOT", tmp_path)
    wrapped = "---\ntitle: x\n---\n\n" + _GOOD_BODY
    with patch.object(
        author_brief, "chat", AsyncMock(return_value=_ok_response(wrapped))
    ):
        r = await author_brief._author_one(
            "frangoul-2024-exa-cel-severe-scd", Subsystem.CLINICAL_PIPELINE,
        )
    assert r.status == "ok"
    out_text = (tmp_path / "clinical-pipeline" / "frangoul-2024-exa-cel-severe-scd.md").read_text()
    # The body should NOT contain the stray "title: x" line as part of the
    # body (it's still in our own frontmatter as 'paper_id', but no spurious
    # `title:` should appear).
    body_after_fm = out_text.split("\n---\n", 1)[1]
    assert "title: x" not in body_after_fm


async def test_author_one_strips_codeblock_wrapper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(author_brief, "BRIEFS_ROOT", tmp_path)
    wrapped = "```markdown\n" + _GOOD_BODY + "\n```\n"
    with patch.object(
        author_brief, "chat", AsyncMock(return_value=_ok_response(wrapped))
    ):
        r = await author_brief._author_one(
            "frangoul-2024-exa-cel-severe-scd", Subsystem.CLINICAL_PIPELINE,
        )
    assert r.status == "ok"


def test_iter_brief_targets_covers_cross_loaded() -> None:
    from scripts.briefs_manifest import iter_brief_targets

    targets = iter_brief_targets()
    # 27 PAPERS dict entries + 2 cross-loaded → 29 total targets.
    assert len(targets) == len(PAPERS) + 2
    pacesa = [s for p, s in targets if p == "pacesa-2024-past-present-future-crispr"]
    assert Subsystem.STRATEGY_TAXONOMY in pacesa
    assert Subsystem.DELIVERY in pacesa
    lumm = [s for p, s in targets if p == "lummerstorfer-2026-non-viral-crispr-carriers"]
    assert Subsystem.DELIVERY in lumm
    assert Subsystem.CLINICAL_PIPELINE in lumm


def test_validate_existing_passes_on_good_brief(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(author_brief, "BRIEFS_ROOT", tmp_path)
    # Write a good brief.
    from datetime import date
    from shared.schemas.source_brief import (
        LicenseTier, SourceBriefDocument, SourceBriefMetadata, render_markdown,
    )
    meta = SourceBriefMetadata(
        paper_id="frangoul-2024-exa-cel-severe-scd",
        subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title="X", source_authors=["A"], source_year=2024,
        source_venue="V", source_doi=None,
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        extraction_date=date.today().isoformat(),
        extraction_llm_id="moonshotai/kimi-k2.6",
        prompt_version="v1",
        verified_by_human=False,
        word_count=len(_GOOD_BODY.split()),
    )
    doc = SourceBriefDocument(metadata=meta, body_markdown=_GOOD_BODY)
    p = tmp_path / "clinical-pipeline" / "frangoul-2024-exa-cel-severe-scd.md"
    p.parent.mkdir(parents=True)
    p.write_text(render_markdown(doc))
    bad = author_brief.validate_existing(verbose=False)
    assert bad == 0


def test_validate_existing_flags_bad_brief(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(author_brief, "BRIEFS_ROOT", tmp_path)
    p = tmp_path / "delivery" / "raguram-2022-therapeutic-in-vivo-delivery-gene-editing.md"
    p.parent.mkdir(parents=True)
    p.write_text("# not a valid brief — no frontmatter\n")
    bad = author_brief.validate_existing(verbose=False)
    assert bad == 1
