"""POST /tools/lookup_gene — NCBI Gene + HGNC canonical-symbol resolution."""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter
from hgnc_client import fetch_hgnc_by_symbol
from ncbi_client import NCBIClient, get_ncbi_client

from shared.schemas.resolution import LookupGeneInput, LookupGeneOutput

router = APIRouter()
_logger = structlog.get_logger(__name__)

_GENE_DB = "gene"


@router.post("/lookup_gene", response_model=LookupGeneOutput)
async def lookup_gene(payload: LookupGeneInput) -> LookupGeneOutput:
    client = get_ncbi_client()
    return await _resolve_gene(payload, client)


async def _resolve_gene(payload: LookupGeneInput, client: NCBIClient) -> LookupGeneOutput:
    query = payload.query
    if query.isdigit():
        uid = query
    else:
        term = f"{query}[Sym] AND human[Organism]"
        search = await client.esearch(db=_GENE_DB, term=term, retmax=1)
        _logger.debug("gene_esearch_response", query=query)
        search_result = _get_dict(search, "esearchresult")
        idlist = _coerce_str_list(search_result.get("idlist"))
        if not idlist:
            return _empty_output(query)
        uid = idlist[0]

    summary = await client.esummary(db=_GENE_DB, ids=[uid])
    _logger.debug("gene_esummary_response", uid=uid)
    entry = _extract_summary_entry(summary, uid)
    if entry is None:
        return _empty_output(query)

    official_symbol = _coerce_optional_str(entry.get("name"))
    description = _coerce_optional_str(entry.get("description"))
    chromosome = _coerce_optional_str(entry.get("chromosome"))
    aliases = _parse_aliases(entry.get("otheraliases"))
    type_of_gene = _coerce_optional_str(entry.get("nomenclaturestatus"))

    hgnc_id: str | None = None
    hgnc_symbol: str | None = None
    mane_select_transcript: str | None = None
    if official_symbol:
        hgnc_doc = await fetch_hgnc_by_symbol(official_symbol)
        if hgnc_doc is not None:
            hgnc_id = _coerce_optional_str(hgnc_doc.get("hgnc_id"))
            hgnc_symbol = _coerce_optional_str(hgnc_doc.get("symbol"))
            mane_select_transcript = _first_mane_select(hgnc_doc.get("mane_select"))

    return LookupGeneOutput(
        query=query,
        ncbi_gene_id=uid,
        hgnc_id=hgnc_id,
        hgnc_symbol=hgnc_symbol,
        aliases=aliases,
        description=description,
        chromosome=chromosome,
        type_of_gene=type_of_gene,
        mane_select_transcript=mane_select_transcript,
    )


def _empty_output(query: str) -> LookupGeneOutput:
    return LookupGeneOutput(
        query=query,
        ncbi_gene_id=None,
        hgnc_id=None,
        hgnc_symbol=None,
        aliases=[],
        description=None,
        chromosome=None,
        type_of_gene=None,
        mane_select_transcript=None,
    )


def _extract_summary_entry(summary: dict[str, Any], uid: str) -> dict[str, Any] | None:
    result_block = _get_dict(summary, "result")
    entry = result_block.get(uid)
    if isinstance(entry, dict):
        return entry
    return None


def _parse_aliases(value: Any) -> list[str]:
    if not isinstance(value, str) or not value.strip():
        return []
    return [piece.strip() for piece in value.split(",") if piece.strip()]


def _first_mane_select(value: Any) -> str | None:
    if isinstance(value, list):
        for item in value:
            if isinstance(item, str) and item:
                return item
        return None
    if isinstance(value, str) and value:
        return value
    return None


def _get_dict(obj: dict[str, Any], key: str) -> dict[str, Any]:
    value = obj.get(key)
    if isinstance(value, dict):
        return value
    return {}


def _coerce_str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _coerce_optional_str(value: Any) -> str | None:
    if isinstance(value, str) and value:
        return value
    return None
