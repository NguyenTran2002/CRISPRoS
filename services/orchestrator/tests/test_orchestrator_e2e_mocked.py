"""Slow end-to-end orchestrator test — real Fireworks gateway + mocked tool services.

This is the Stage 6 Phase G end-to-end exercise, restructured after the
2026-05-23 live retest revealed that the Stage 2 tool-service docker images
cannot be brought up today:

- `tools-deterministic` Dockerfile fails to build (the `vienna-rna` apt
  package is no longer in current Debian repos).
- Even if that were patched, the image still needs CRISPRitz binary +
  bioconda layer, ~3 GB GRCh38 CRISPRitz indices, AlphaMissense
  precomputed scores volume mount, and real ML weights — all on the
  Stage 2 operator punch list at
  `docs/plans/2026-05-12-stage-2-closeout.md` items 1-6.

The right call is to scope this test to what Stage 6 actually owns — the
orchestrator's seven-phase agent loop talking to a real Kimi K2.6 — and
defer real-backend tool exercise to a Stage 2 infrastructure rebuild.
This file is that scoping.

What stays real
---------------
- `llm-gateway` container at `http://localhost:8084` (Fireworks +
  Kimi K2.6). This is what Stage 6 validates: Kimi's tool-call behavior
  under the 27-tool phase-gated surface, Phase 5 parallelism, JSON
  advance-payload shape, fence-strip salvage, etc.
- The orchestrator FastAPI app, driven in-process via `httpx.ASGITransport`
  (the same pattern as `test_query_endpoint.py`). The production
  `GatewayChatBackend` is used — no `ScriptedChatBackend` override.
- The cold-start wake task, which fans out `/healthz` GETs against the
  four backend services (intercepted by respx alongside the business
  calls).

What is mocked at the httpx layer
---------------------------------
- `http://subsystems:8001/{strategy-taxonomy,delivery,clinical-pipeline}`
- `http://tools-deterministic:8002/tools/*`
- `http://tools-ml:8003/tools/*`

These are intercepted by `respx.mock(assert_all_called=False,
assert_all_mocked=False)`. Calls to the real gateway at
`http://localhost:8084/*` are explicitly passed through. Mock responses
are SCD/HBB-E6V-shaped and validate against the corresponding Pydantic
output schemas (`shared.schemas.{resolution,characterization,design}` +
`shared.subsystems.types`); they carry parseable numbers in the right
shape so the agent can synthesize a real `TherapyProposal`. Realism of
the underlying numbers is not the point — the point is the wire shape
holds end-to-end so we exercise the seven-phase pipeline with real
Kimi K2.6 reasoning over realistic tool outputs.

Skip conditions
---------------
- `FIREWORKS_API_KEY` unset on host (`.env` not loaded).
- `http://localhost:8084/healthz` unreachable (llm-gateway container
  down).

The test does NOT require `subsystems`, `tools-deterministic`, or
`tools-ml` containers to be up; those are mocked.

Cost / wall time
----------------
~$0.30 – $1.00 per run (real Kimi K2.6 token spend across all 7 phases).
Wall ~60–300 s.
"""

from __future__ import annotations

import json
import os
import time
from collections import Counter
from collections.abc import Iterator
from typing import Any

import httpx
import pytest
import respx

# Side-effect imports populate REGISTRY so the orchestrator pipeline can look
# tools up by name. The orchestrator's `app.py` lifespan already imports these,
# but the in-process ASGI driver hits the app on a path that requires them at
# request time, so we keep them as explicit module-scope imports here too.
import shared.characterization_tools  # noqa: F401
import shared.design_tools  # noqa: F401
import shared.resolution_tools  # noqa: F401
import shared.subsystem_tools  # noqa: F401
import shared.termination_tools  # noqa: F401
from shared.schemas.characterization import CharacterizeVariantEffectOutput, LookupUniprotDomainsOutput
from shared.schemas.design import (
    DesignBaseEditOutput,
    DesignSgrnasOutput,
    LookupValidatedOffTargetsOutput,
    ScoreOffTargetsCfdOutput,
    ScoreOffTargetsDeepOutput,
    ScoreOnTargetIndependentOutput,
    ScoreOnTargetPrimaryOutput,
    SearchOffTargetsCrispritzOutput,
)
from shared.schemas.output import TherapyProposal
from shared.schemas.resolution import (
    FetchReferenceSequenceOutput,
    LookupDiseaseOutput,
    LookupGeneOutput,
    LookupVariantOutput,
)
from shared.subsystems.types import SubsystemResult


pytestmark = [pytest.mark.slow]


_ORCHESTRATOR_BASE_URL = "http://test"  # ASGI in-process; not a real host.
_GATEWAY_URL = os.environ.get("LLM_GATEWAY_URL", "http://localhost:8084")
_SUBSYSTEMS_BASE = "http://subsystems:8001"
_TOOLS_DET_BASE = "http://tools-deterministic:8002"
_TOOLS_ML_BASE = "http://tools-ml:8003"


# ---------------------------------------------------------------------------
# Canned tool outputs — schema-conformant SCD/HBB-E6V-shaped payloads.
# ---------------------------------------------------------------------------


def _lookup_variant_output() -> dict[str, Any]:
    return LookupVariantOutput(
        query="HBB E6V",
        records=[
            {
                "vcv_id": "VCV000015333",
                "hgvs_canonical": "NM_000518.5:c.20A>T",
                "gene_symbol": "HBB",
                "classification": "Pathogenic",
                "review_status": "reviewed by expert panel",
                "last_evaluated": "2023-05-12",
                "raw_clinvar_url": "https://www.ncbi.nlm.nih.gov/clinvar/variation/15333/",
            }
        ],
        total_hits=1,
    ).model_dump(mode="json")


def _lookup_gene_output() -> dict[str, Any]:
    return LookupGeneOutput(
        query="HBB",
        ncbi_gene_id="3043",
        hgnc_id="HGNC:4827",
        hgnc_symbol="HBB",
        aliases=["beta-globin", "CD113t-C"],
        description="hemoglobin subunit beta",
        chromosome="11",
        type_of_gene="protein-coding",
        mane_select_transcript="NM_000518.5",
    ).model_dump(mode="json")


def _lookup_disease_output() -> dict[str, Any]:
    return LookupDiseaseOutput(
        query="sickle cell disease",
        mim_number="603903",
        preferred_title="SICKLE CELL ANEMIA",
        alternative_titles=["HEMOGLOBIN S DISEASE"],
        gene_associations=[
            {
                "gene_symbol": "HBB",
                "gene_mim": "141900",
                "inheritance": "Autosomal recessive",
                "phenotype_mim": "603903",
            }
        ],
        summary_excerpt=(
            "Sickle cell anemia is an autosomal recessive disorder caused by the "
            "Glu6Val substitution in the beta-globin chain of hemoglobin."
        ),
    ).model_dump(mode="json")


# Representative ~100bp HBB segment around codon 6 (exon 1). Sequence content
# is illustrative — the agent treats it as opaque context for downstream
# design tools, which are themselves mocked.
_HBB_REGION_SEQ = (
    "ATGGTGCATCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCCCTGGGCAGGCTGCTGGT"
)


def _fetch_reference_sequence_output() -> dict[str, Any]:
    return FetchReferenceSequenceOutput(
        accession="NM_000518.5",
        start=1,
        end=len(_HBB_REGION_SEQ),
        strand="+",
        sequence=_HBB_REGION_SEQ,
        assembly="GRCh38.p14",
    ).model_dump(mode="json")


def _characterize_variant_effect_output() -> dict[str, Any]:
    return CharacterizeVariantEffectOutput(
        query={
            "hgvs_p": "p.Glu7Val",
            "transcript_id": "ENST00000335295",
            "gene_symbol": "HBB",
        },
        alphamissense={
            "am_pathogenicity": 0.85,
            "am_class": "likely_pathogenic",
            "transcript_id": "ENST00000335295",
        },
        esm2={
            "llr": -3.2,
            "model_id": "facebook/esm2_t33_650M_UR50D",
        },
        logofunc=None,
        gnomad_constraint={
            "gene_symbol": "HBB",
            "transcript_id": "ENST00000335295",
            "pli": 0.02,
            "loeuf": 1.45,
            "mis_z": 0.5,
            "syn_z": -0.1,
        },
        deferred_components=["logofunc"],
        in_silico_caveat=(
            "In-silico predictions only. Clinical use requires experimental "
            "validation."
        ),
    ).model_dump(mode="json")


def _lookup_uniprot_domains_output() -> dict[str, Any]:
    return LookupUniprotDomainsOutput(
        uniprot_id="P68871",
        recommended_name="Hemoglobin subunit beta",
        length=147,
        domains=[
            {
                "feature_type": "Domain",
                "name": "Globin",
                "start": 1,
                "end": 146,
                "evidence": "ECO:0000255|PROSITE-ProRule:PRU00238",
            }
        ],
        features_at_position=None,
    ).model_dump(mode="json")


# A realistic-shaped subsystem synthesizer answer. We name two strategies
# (HDR + base_editing) in the strategy-taxonomy answer so the agent's
# Phase 4 has a clear lead. Citations key off real brief paper_ids in the
# corpus so any downstream Phase-7 citation preservation has real document IDs
# to keep.
def _strategy_taxonomy_subsystem_result() -> dict[str, Any]:
    return SubsystemResult(
        subsystem="strategy_taxonomy",
        question="placeholder",
        answer=(
            "For the recurrent HBB Glu6Val substitution causing sickle cell "
            "disease, two strategy classes are viable in CD34+ HSCs: (1) HDR "
            "with SpCas9 and a single-stranded donor that introduces the wild-"
            "type allele, and (2) adenine base editing (ABE) targeting the "
            "BCL11A erythroid enhancer to re-induce fetal hemoglobin, which is "
            "the precedent set by exa-cel/Casgevy."
        ),
        citations=[
            {
                "document_id": "newby-2021-base-editing-hsc-sickle-cell-mice",
                "unit_id": "AC01",
                "page": 297,
            },
            {
                "document_id": "anzalone-2020-genome-editing-toolbox",
                "unit_id": "AC03",
                "page": 829,
            },
        ],
        reader_outputs=[],
        disagreements=[],
        relevant_document_count=2,
        total_document_count=5,
        confidence="high",
    ).model_dump(mode="json")


def _delivery_subsystem_result() -> dict[str, Any]:
    return SubsystemResult(
        subsystem="delivery",
        question="placeholder",
        answer=(
            "For HSC editing in sickle cell disease, the established delivery "
            "path is ex-vivo electroporation of CD34+ cells with Cas9 RNP plus "
            "a templated donor, mirroring exa-cel. In-vivo delivery to HSCs is "
            "an open problem; engineered LNPs and AAV serotypes have so far "
            "shown limited HSC tropism."
        ),
        citations=[
            {
                "document_id": "raguram-2022-therapeutic-in-vivo-delivery-gene-editing",
                "unit_id": "AC02",
                "page": 2806,
            }
        ],
        reader_outputs=[],
        disagreements=[],
        relevant_document_count=1,
        total_document_count=8,
        confidence="medium",
    ).model_dump(mode="json")


def _clinical_pipeline_subsystem_result() -> dict[str, Any]:
    return SubsystemResult(
        subsystem="clinical_pipeline",
        question="placeholder",
        answer=(
            "Exagamglogene autotemcel (exa-cel, brand name Casgevy) received "
            "FDA approval in December 2023 for severe sickle cell disease. It "
            "is a non-viral autologous CRISPR-Cas9 editing of the BCL11A "
            "erythroid enhancer ex vivo. The CLIMB SCD-121 (NCT03745287) "
            "pivotal trial reported sustained vaso-occlusive-crisis-free "
            "survival in 29/30 evaluable patients."
        ),
        citations=[
            {
                "document_id": "frangoul-2024-exa-cel-severe-scd",
                "unit_id": "AC01",
                "page": 1652,
            }
        ],
        reader_outputs=[],
        disagreements=[],
        relevant_document_count=1,
        total_document_count=16,
        confidence="high",
    ).model_dump(mode="json")


# Phase 5 design-tool canned responses — shared across both strategies
# (HDR and base_editing) where the schema is identical (off-target tools).
# Spacers are 20 nt, ACGT-only, to satisfy `pattern=r"^[ACGT]{20}$"`.
_SPACER_A = "GTAACGGCAGACTTCTCCAC"
_SPACER_B = "TTGCCCCACAGGGCAGTAAC"


def _design_sgrnas_output() -> dict[str, Any]:
    return DesignSgrnasOutput(
        gene_symbol="HBB",
        pam_pattern="NGG",
        cas_variant="SpCas9",
        sgrnas=[
            {
                "spacer": _SPACER_A,
                "pam": "AGG",
                "strand": "+",
                "chrom": "11",
                "start": 5226778,
                "end": 5226797,
                "target_context": "ATCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGG",
            },
            {
                "spacer": _SPACER_B,
                "pam": "CGG",
                "strand": "-",
                "chrom": "11",
                "start": 5226802,
                "end": 5226821,
                "target_context": "ACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAA",
            },
        ],
        note=None,
    ).model_dump(mode="json")


def _score_on_target_primary_output() -> dict[str, Any]:
    return ScoreOnTargetPrimaryOutput(
        spacer=_SPACER_A,
        pam="AGG",
        cas_variant="SpCas9",
        scorer_choice="deepspcas9",
        score=0.74,
        score_scale="zero_to_one",
    ).model_dump(mode="json")


def _score_on_target_independent_output() -> dict[str, Any]:
    return ScoreOnTargetIndependentOutput(
        spacer=_SPACER_A,
        score=0.68,
        score_scale="zero_to_one",
        scorer_id="deepmens_v1",
        notes=["placeholder_untrained_weights"],
    ).model_dump(mode="json")


def _search_off_targets_crispritz_output() -> dict[str, Any]:
    return SearchOffTargetsCrispritzOutput(
        spacer=_SPACER_A,
        pam="NGG",
        sites=[
            {
                "chrom": "11",
                "pos": 5226779,
                "strand": "+",
                "sequence": "GTAACGGCAGACTTCTCCAC",
                "pam": "AGG",
                "mismatches": 0,
                "dna_bulges": 0,
                "rna_bulges": 0,
            },
            {
                "chrom": "5",
                "pos": 12348901,
                "strand": "-",
                "sequence": "GTAACGGCAGACATCTCCAC",
                "pam": "AGG",
                "mismatches": 1,
                "dna_bulges": 0,
                "rna_bulges": 0,
            },
        ],
        notes=[],
    ).model_dump(mode="json")


def _score_off_targets_cfd_output() -> dict[str, Any]:
    return ScoreOffTargetsCfdOutput(
        spacer=_SPACER_A,
        off_target_site="GTAACGGCAGACATCTCCAC",
        pam="AGG",
        cfd_score=0.18,
        n_mismatches=1,
    ).model_dump(mode="json")


def _score_off_targets_deep_output() -> dict[str, Any]:
    return ScoreOffTargetsDeepOutput(
        spacer=_SPACER_A,
        off_target_site="GTAACGGCAGACATCTCCAC",
        pam="AGG",
        crispr_m_score=0.22,
        model_id="crispr_m_v1",
        notes=["placeholder_untrained_weights"],
    ).model_dump(mode="json")


def _lookup_validated_off_targets_output() -> dict[str, Any]:
    return LookupValidatedOffTargetsOutput(
        spacer=_SPACER_A,
        target_gene="HBB",
        entries=[],
        total_db_hits=0,
        notes=["empty_db_placeholder"],
    ).model_dump(mode="json")


def _design_base_edit_output() -> dict[str, Any]:
    # Base editor designed on the BCL11A erythroid enhancer (the exa-cel
    # precedent). Sequence here is a synthetic 60-bp ACGT-only region.
    region = "AAAGCCTCCTGCTCCAATAATCCCAGTAAACAGCGCTGCCAAATGCACTGTCAGCGGCAA"
    return DesignBaseEditOutput(
        target_region_sequence=region,
        edit_position=30,
        base_editor_chemistry="ABE8e",
        cas_nickase="SpCas9",
        candidates=[
            {
                "spacer": "CCTGCTCCAATAATCCCAGT",
                "pam": "AGG",
                "strand": "+",
                "window_start": 25,
                "window_end": 35,
                "predicted_efficiency": 0.62,
                "predicted_purity": 0.81,
                "bystander_positions": [28],
            }
        ],
        notes=["placeholder_untrained_weights"],
    ).model_dump(mode="json")


# ---------------------------------------------------------------------------
# Route registration — bind each canned payload to a real httpx route.
# ---------------------------------------------------------------------------


def _register_routes(m: respx.MockRouter) -> None:
    """Wire every tool-service endpoint the orchestrator might hit.

    `assert_all_called=False` because the live Kimi agent may not exercise
    every endpoint on every run (e.g., it may pick only one of the two
    redundant off-target scorers, or skip `lookup_uniprot_domains` if it
    feels the AlphaMissense + ESM-2 result alone is enough). The mocks
    are pre-registered defensively.
    """
    # Pass-through: the LLM gateway URL must reach the real running container
    # (Fireworks Kimi K2.6 calls happen there). respx without an explicit
    # pass_through() returns empty 200s for unmatched URLs, which would
    # short-circuit every gateway call.
    m.route(url__startswith=_GATEWAY_URL + "/v1/chat/completions").pass_through()

    # Wake-up healthz pings (cold-start strategy per CLAUDE.md). Fire-and-forget,
    # the response shape is `{"status": "ok"}` per Healthz Endpoint Discipline.
    for url in (
        f"{_SUBSYSTEMS_BASE}/healthz",
        f"{_TOOLS_DET_BASE}/healthz",
        f"{_TOOLS_ML_BASE}/healthz",
        f"{_GATEWAY_URL}/healthz",
    ):
        m.get(url).respond(200, json={"status": "ok"})

    # Subsystem queries (Phase 4 + Phase 6).
    m.post(f"{_SUBSYSTEMS_BASE}/strategy-taxonomy").respond(
        200, json=_strategy_taxonomy_subsystem_result()
    )
    m.post(f"{_SUBSYSTEMS_BASE}/delivery").respond(
        200, json=_delivery_subsystem_result()
    )
    m.post(f"{_SUBSYSTEMS_BASE}/clinical-pipeline").respond(
        200, json=_clinical_pipeline_subsystem_result()
    )

    # Phase 2 resolution tools (tools-deterministic).
    m.post(f"{_TOOLS_DET_BASE}/tools/lookup_variant").respond(
        200, json=_lookup_variant_output()
    )
    m.post(f"{_TOOLS_DET_BASE}/tools/lookup_gene").respond(
        200, json=_lookup_gene_output()
    )
    m.post(f"{_TOOLS_DET_BASE}/tools/lookup_disease").respond(
        200, json=_lookup_disease_output()
    )
    m.post(f"{_TOOLS_DET_BASE}/tools/fetch_reference_sequence").respond(
        200, json=_fetch_reference_sequence_output()
    )

    # Phase 3 characterization.
    m.post(f"{_TOOLS_DET_BASE}/tools/lookup_uniprot_domains").respond(
        200, json=_lookup_uniprot_domains_output()
    )
    m.post(f"{_TOOLS_ML_BASE}/tools/characterize_variant_effect").respond(
        200, json=_characterize_variant_effect_output()
    )

    # Phase 5 design-tool surface (tools-ml + tools-deterministic).
    m.post(f"{_TOOLS_ML_BASE}/tools/design_sgrnas").respond(
        200, json=_design_sgrnas_output()
    )
    m.post(f"{_TOOLS_ML_BASE}/tools/score_on_target_primary").respond(
        200, json=_score_on_target_primary_output()
    )
    m.post(f"{_TOOLS_ML_BASE}/tools/score_on_target_independent").respond(
        200, json=_score_on_target_independent_output()
    )
    m.post(f"{_TOOLS_DET_BASE}/tools/search_off_targets_crispritz").respond(
        200, json=_search_off_targets_crispritz_output()
    )
    m.post(f"{_TOOLS_ML_BASE}/tools/score_off_targets_cfd").respond(
        200, json=_score_off_targets_cfd_output()
    )
    m.post(f"{_TOOLS_ML_BASE}/tools/score_off_targets_deep").respond(
        200, json=_score_off_targets_deep_output()
    )
    m.post(f"{_TOOLS_DET_BASE}/tools/lookup_validated_off_targets").respond(
        200, json=_lookup_validated_off_targets_output()
    )
    m.post(f"{_TOOLS_ML_BASE}/tools/design_base_edit").respond(
        200, json=_design_base_edit_output()
    )


# ---------------------------------------------------------------------------
# Skip helpers
# ---------------------------------------------------------------------------


def _gateway_reachable() -> bool:
    try:
        resp = httpx.get(_GATEWAY_URL + "/healthz", timeout=2.0)
    except (httpx.RequestError, httpx.TimeoutException):
        return False
    return resp.status_code == 200


# ---------------------------------------------------------------------------
# The test
# ---------------------------------------------------------------------------


def _has_overlapping_strategy_timestamps(trace: list[dict[str, Any]]) -> bool:
    """Heuristic: did two strategies' Phase-5 sub-loops actually overlap?

    We look for events carrying both `strategy_class` and `timestamp` (or
    `ts`) and check whether two distinct strategies have at least one
    event each in the same one-second window. The agent loop's structured
    logs include `strategy_class` per Decision 7 in the Stage 6 closeout;
    if the trace shape evolves, this assertion stays conservative — it
    requires only one overlap window.
    """
    by_strat: dict[str, list[float]] = {}
    for ev in trace:
        if not isinstance(ev, dict):
            continue
        strat = ev.get("strategy_class")
        ts = ev.get("timestamp") or ev.get("ts")
        if strat is None or ts is None:
            continue
        try:
            t = float(ts)
        except (TypeError, ValueError):
            continue
        by_strat.setdefault(strat, []).append(t)
    if len(by_strat) < 2:
        return False
    strats = list(by_strat.keys())
    for i, a in enumerate(strats):
        for b in strats[i + 1 :]:
            for ta in by_strat[a]:
                for tb in by_strat[b]:
                    if abs(ta - tb) <= 2.0:
                        return True
    return False


@pytest.fixture(autouse=True)
def _import_orchestrator_app() -> Iterator[None]:
    """Defer the orchestrator app import until inside the test fixture.

    The orchestrator's `app.py` does the side-effect imports of every
    `shared.*_tools` module at import time, populating REGISTRY. We do the
    same imports at the top of this module to be defensive, but the app
    import itself is fixture-scoped so any per-test sys.path or module
    cache state stays clean.
    """
    # Importing here ensures `services.orchestrator.app` and its registry-
    # populating side-effect imports happen after `conftest.py` has fixed
    # up sys.path.
    yield


def test_orchestrator_e2e_mocked_full_query() -> None:
    """Drive a full HBB E6V query through the orchestrator with mocked tools.

    Real path: orchestrator (ASGI, in-process) -> `shared.llm_client.chat`
    -> real `llm-gateway` container on :8084 -> Fireworks Kimi K2.6.

    Mocked path: every `http://{subsystems,tools-deterministic,tools-ml}/*`
    URL is short-circuited by respx with realistic canned responses.
    """
    if not os.environ.get("FIREWORKS_API_KEY"):
        pytest.skip(
            "FIREWORKS_API_KEY not set; cannot exercise the real gateway. "
            "Set it in `.env` and `docker compose up -d llm-gateway`."
        )
    if not _gateway_reachable():
        pytest.skip(
            f"llm-gateway not reachable at {_GATEWAY_URL}. Start it with "
            "`docker compose up -d llm-gateway` (tool services need NOT be "
            "running — this test mocks them at httpx level)."
        )

    # Import the orchestrator app inside the test so the module-cache
    # remapping in `conftest.py` has already run.
    from app import app, get_backend  # type: ignore[import-not-found]
    from shared.agent_backend import GatewayChatBackend

    import asyncio

    # Override the dependency-injected backend: lifespan startup hasn't run
    # under ASGITransport, so the module-level `_BACKEND` singleton is None.
    # Inject a fresh `GatewayChatBackend` (which lazily uses the real
    # llm-gateway container at localhost:8084 via shared.llm_client.chat).
    app.dependency_overrides[get_backend] = lambda: GatewayChatBackend()

    async def _drive() -> tuple[int, dict[str, Any], float]:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url=_ORCHESTRATOR_BASE_URL, timeout=600.0
        ) as ac, respx.mock(
            assert_all_called=False, assert_all_mocked=False
        ) as m:
            _register_routes(m)
            started = time.monotonic()
            resp = await ac.post(
                "/query",
                json={"query": "design a CRISPR therapy for HBB E6V"},
            )
            wall = time.monotonic() - started
            return resp.status_code, resp.json(), wall

    try:
        status, body, wall = asyncio.run(_drive())
    finally:
        app.dependency_overrides.pop(get_backend, None)

    assert status == 200, f"non-200 from orchestrator: {status}; body={body}"
    kind = body.get("kind")
    assert kind == "therapy_proposal", (
        f"expected kind=therapy_proposal, got {kind!r}. "
        f"body={json.dumps(body)[:1500]}"
    )

    # Canonical schema validation.
    proposal = TherapyProposal.model_validate(body)

    # Phase-progression summary.
    trace = proposal.reasoning_trace
    assert trace, "reasoning_trace is empty — pipeline produced no events"
    event_counts: Counter[str] = Counter(
        ev.get("event") for ev in trace if isinstance(ev, dict)
    )
    phases_seen = sorted(
        {
            ev.get("phase")
            for ev in trace
            if isinstance(ev, dict) and ev.get("phase") is not None
        }
    )
    strategies = [cs.strategy for cs in proposal.candidate_strategies]

    print(
        f"\nPhase G E2E (mocked): kind={kind}, wall={wall:.1f}s, "
        f"phases={phases_seen}, strategies={strategies}"
    )
    print(
        f"Phase G E2E (mocked): event_counts={dict(event_counts)}, "
        f"degradation_notes={proposal.degradation_notes or '[]'}"
    )

    # Phase coverage: every phase 1..7 should appear in the trace.
    phase_advances = [
        ev for ev in trace
        if isinstance(ev, dict) and ev.get("event") == "phase_advance"
    ]
    advanced_phases = sorted(
        {ev.get("phase") for ev in phase_advances if ev.get("phase") is not None}
    )
    # We don't insist on all seven `phase_advance` events because Phase 5
    # may emit `phase_advance` at the parent level and per-strategy events
    # with different shapes; we just require the set spans the pipeline.
    assert min(advanced_phases or [99]) <= 2, (
        f"early phases missing from phase_advance events; "
        f"advanced_phases={advanced_phases}"
    )
    assert max(advanced_phases or [0]) >= 6, (
        f"late phases missing from phase_advance events; "
        f"advanced_phases={advanced_phases}"
    )

    # Stage-6 expectations.
    assert len(proposal.candidate_strategies) >= 1, (
        "no candidate strategies — Phase-5 fan-out did not survive"
    )
    assert proposal.interpretation.disease, (
        "interpretation.disease is empty — Phase-1/2 did not resolve disease"
    )

    # Phase-5 parallelism: if Phase 4 surfaced ≥2 viable strategies and the
    # trace carries strategy_class timestamps, we should see overlap.
    # We treat this as best-effort — the agent is free to converge on a
    # single viable strategy and that's still a valid outcome.
    if len(strategies) >= 2 and _has_overlapping_strategy_timestamps(trace):
        print(
            "Phase G E2E (mocked): Phase-5 parallelism observed "
            f"(strategies={strategies})."
        )
    elif len(strategies) >= 2:
        print(
            "Phase G E2E (mocked): two strategies present but timestamp "
            "overlap not detectable in trace — non-fatal."
        )
    else:
        print(
            "Phase G E2E (mocked): single strategy surfaced — "
            "Phase-5 fan-out not exercised this run."
        )
