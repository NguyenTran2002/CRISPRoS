"""POST /tools/lookup_disease — OMIM disease resolution.

NOTE: Responses carry `license_tier: runtime_only` per resources-v1.2.md §9.
Callers MUST NOT persist OMIM payloads to disk.
"""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter
from omim_client import OMIMClient, get_omim_client

from shared.schemas.resolution import (
    GeneAssociation,
    LookupDiseaseInput,
    LookupDiseaseOutput,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)

_SUMMARY_MAX_CHARS = 500


@router.post("/lookup_disease", response_model=LookupDiseaseOutput)
async def lookup_disease(payload: LookupDiseaseInput) -> LookupDiseaseOutput:
    client = get_omim_client()
    return await _resolve_disease(payload, client)


async def _resolve_disease(payload: LookupDiseaseInput, client: OMIMClient) -> LookupDiseaseOutput:
    search = await client.search(payload.query)
    _logger.debug("omim_search_response", query=payload.query)

    mim_number = _top_mim_from_search(search)
    if mim_number is None:
        return _empty_output(payload.query)

    entry_payload = await client.entry(mim_number)
    _logger.debug("omim_entry_response", mim=mim_number)
    entry = _extract_entry(entry_payload)
    if entry is None:
        return _empty_output(payload.query)

    titles = _get_dict(entry, "titles")
    preferred_title = _coerce_optional_str(titles.get("preferredTitle"))
    alternative_titles = _parse_alternative_titles(titles.get("alternativeTitles"))

    gene_associations = _parse_gene_associations(entry.get("geneMap"))
    summary_excerpt = _parse_summary_excerpt(entry.get("textSectionList"))

    return LookupDiseaseOutput(
        query=payload.query,
        mim_number=mim_number,
        preferred_title=preferred_title,
        alternative_titles=alternative_titles,
        gene_associations=gene_associations,
        summary_excerpt=summary_excerpt,
    )


def _empty_output(query: str) -> LookupDiseaseOutput:
    return LookupDiseaseOutput(
        query=query,
        mim_number=None,
        preferred_title=None,
        alternative_titles=[],
        gene_associations=[],
        summary_excerpt=None,
    )


def _top_mim_from_search(search: dict[str, Any]) -> str | None:
    omim_block = _get_dict(search, "omim")
    response = _get_dict(omim_block, "searchResponse")
    entry_list = response.get("entryList")
    if not isinstance(entry_list, list) or not entry_list:
        return None
    first = entry_list[0]
    if not isinstance(first, dict):
        return None
    entry = _get_dict(first, "entry")
    mim = entry.get("mimNumber")
    if isinstance(mim, int):
        return str(mim)
    if isinstance(mim, str) and mim:
        return mim
    return None


def _extract_entry(entry_payload: dict[str, Any]) -> dict[str, Any] | None:
    omim_block = _get_dict(entry_payload, "omim")
    entry_list = omim_block.get("entryList")
    if not isinstance(entry_list, list) or not entry_list:
        return None
    first = entry_list[0]
    if not isinstance(first, dict):
        return None
    entry = first.get("entry")
    if isinstance(entry, dict):
        return entry
    return None


def _parse_alternative_titles(value: Any) -> list[str]:
    if not isinstance(value, str) or not value.strip():
        return []
    return [piece.strip() for piece in value.split(";;") if piece.strip()]


def _parse_gene_associations(value: Any) -> list[GeneAssociation]:
    if not isinstance(value, dict):
        return []
    phenotype_list = value.get("phenotypeMapList")
    if not isinstance(phenotype_list, list):
        return []
    out: list[GeneAssociation] = []
    for wrapper in phenotype_list:
        if not isinstance(wrapper, dict):
            continue
        pmap = wrapper.get("phenotypeMap")
        if not isinstance(pmap, dict):
            continue
        out.append(
            GeneAssociation(
                gene_symbol=_coerce_optional_str(pmap.get("approvedGeneSymbols")),
                gene_mim=_coerce_optional_mim(pmap.get("mimNumber")),
                inheritance=_coerce_optional_str(pmap.get("phenotypeInheritance")),
                phenotype_mim=_coerce_optional_mim(pmap.get("phenotypeMimNumber")),
            )
        )
    return out


def _parse_summary_excerpt(value: Any) -> str | None:
    if not isinstance(value, list) or not value:
        return None

    description_text: str | None = None
    first_text: str | None = None
    for wrapper in value:
        if not isinstance(wrapper, dict):
            continue
        section = wrapper.get("textSection")
        if not isinstance(section, dict):
            continue
        content = section.get("textSectionContent")
        if not isinstance(content, str) or not content:
            continue
        if first_text is None:
            first_text = content
        name = section.get("textSectionName")
        if isinstance(name, str) and name.lower() == "description" and description_text is None:
            description_text = content

    chosen = description_text if description_text is not None else first_text
    if chosen is None:
        return None
    return chosen[:_SUMMARY_MAX_CHARS]


def _get_dict(obj: dict[str, Any], key: str) -> dict[str, Any]:
    value = obj.get(key)
    if isinstance(value, dict):
        return value
    return {}


def _coerce_optional_str(value: Any) -> str | None:
    if isinstance(value, str) and value:
        return value
    return None


def _coerce_optional_mim(value: Any) -> str | None:
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str) and value:
        return value
    return None
