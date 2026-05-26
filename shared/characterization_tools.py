"""Phase-3 characterization tools — remote stubs registered into REGISTRY.

The orchestrator imports this module at startup so its REGISTRY is populated
with the characterization tools. Actual implementations live in
services/tools-deterministic/tools/<tool>.py (or tools-ml for ML-bearing
tools) and are reached via endpoint_url-driven dispatch through
shared.tool_wrapper.call_tool.
"""

from __future__ import annotations

from shared.schemas.characterization import (
    CharacterizeVariantEffectInput,
    CharacterizeVariantEffectOutput,
    LookupUniprotDomainsInput,
    LookupUniprotDomainsOutput,
)
from shared.tool_registry import register_tool

_TOOLS_DETERMINISTIC_BASE_URL = "http://tools-deterministic:8002/tools"
_TOOLS_ML_BASE_URL = "http://tools-ml:8003/tools"


@register_tool(
    name="lookup_uniprot_domains",
    description="Call during Phase 3 to map a missense variant's protein position to its host domain / region (active site, binding pocket, transmembrane helix) for downstream variant-effect interpretation. Returns UniProt functional domains, regions, and active sites for the protein, optionally flagging the features that overlap the given residue position.",
    phases=frozenset({3}),
    input_schema=LookupUniprotDomainsInput,
    output_schema=LookupUniprotDomainsOutput,
    endpoint_url=f"{_TOOLS_DETERMINISTIC_BASE_URL}/lookup_uniprot_domains",
)
async def _lookup_uniprot_domains_stub(
    args: LookupUniprotDomainsInput,
) -> LookupUniprotDomainsOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")


@register_tool(
    name="characterize_variant_effect",
    description="Aggregate AlphaMissense pathogenicity, ESM-2 log-likelihood ratio, and gnomAD gene constraint for a missense variant in one call to characterize residue-level damage.",
    phases=frozenset({3}),
    input_schema=CharacterizeVariantEffectInput,
    output_schema=CharacterizeVariantEffectOutput,
    endpoint_url=f"{_TOOLS_ML_BASE_URL}/characterize_variant_effect",
)
async def _characterize_variant_effect_stub(
    args: CharacterizeVariantEffectInput,
) -> CharacterizeVariantEffectOutput:  # pragma: no cover
    raise NotImplementedError("Remote stub; call via shared.tool_wrapper.call_tool")
