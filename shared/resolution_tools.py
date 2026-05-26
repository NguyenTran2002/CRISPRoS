"""Phase-2 resolution tools — remote stubs registered into shared.tool_registry.REGISTRY.

The orchestrator imports this module at startup so its REGISTRY is populated
with the resolution tools. Actual implementations live in
services/tools-deterministic/tools/<tool>.py and are reached via
endpoint_url-driven dispatch through shared.tool_wrapper.call_tool.
"""

from __future__ import annotations

from shared.schemas.resolution import (
    FetchReferenceSequenceInput,
    FetchReferenceSequenceOutput,
    LookupDiseaseInput,
    LookupDiseaseOutput,
    LookupGeneInput,
    LookupGeneOutput,
    LookupVariantInput,
    LookupVariantOutput,
)
from shared.tool_registry import register_tool

_BASE_URL = "http://tools-deterministic:8002/tools"


@register_tool(
    name="lookup_variant",
    description="Resolve an HGVS expression, rsID, or symbol+variant token to ClinVar records with VCV ID, canonical HGVS, review status, and pathogenicity classification; call in Phase 2 once per variant token to canonicalize the allele before downstream design.",
    phases=frozenset({2}),
    input_schema=LookupVariantInput,
    output_schema=LookupVariantOutput,
    endpoint_url=f"{_BASE_URL}/lookup_variant",
)
async def _lookup_variant_stub(args: LookupVariantInput) -> LookupVariantOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="lookup_gene",
    description="Resolve a gene alias, official symbol, or NCBI Gene ID to the HGNC-canonical symbol with NCBI Gene ID, chromosome, MANE Select transcript, and aliases; call in Phase 2 to normalize each gene token before sequence or variant work.",
    phases=frozenset({2}),
    input_schema=LookupGeneInput,
    output_schema=LookupGeneOutput,
    endpoint_url=f"{_BASE_URL}/lookup_gene",
)
async def _lookup_gene_stub(args: LookupGeneInput) -> LookupGeneOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="lookup_disease",
    description="Look up an OMIM gene-disease summary for a disease name, returning MIM number, preferred and alternative titles, and associated genes with inheritance; call in Phase 2 to anchor the indication and surface causal gene candidates. OMIM-only in v1 (Orphanet / MONDO deferred to v2). Returns the OMIM disease record + canonical gene linkage. Coverage is mendelian-heavy; somatic / multifactorial / non-OMIM conditions return null without error.",
    phases=frozenset({2}),
    input_schema=LookupDiseaseInput,
    output_schema=LookupDiseaseOutput,
    endpoint_url=f"{_BASE_URL}/lookup_disease",
)
async def _lookup_disease_stub(args: LookupDiseaseInput) -> LookupDiseaseOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="fetch_reference_sequence",
    description="Retrieve the GRCh38.p14 reference nucleotide sequence for a 1-based inclusive coordinate range on a given NCBI accession and strand. Call in Phase 2 once the target locus is pinned, or in Phase 5 base-editing sub-loop to obtain target_region_sequence when only chrN:start-end coordinates are available from Phase 4.",
    phases=frozenset({2, 5}),
    input_schema=FetchReferenceSequenceInput,
    output_schema=FetchReferenceSequenceOutput,
    endpoint_url=f"{_BASE_URL}/fetch_reference_sequence",
)
async def _fetch_reference_sequence_stub(
    args: FetchReferenceSequenceInput,
) -> FetchReferenceSequenceOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")
