"""POST /tools/lookup_variant — ClinVar resolution via NCBI E-utilities."""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter
from ncbi_client import NCBIClient, get_ncbi_client

from shared.schemas.resolution import ClinVarRecord, LookupVariantInput, LookupVariantOutput

router = APIRouter()
_logger = structlog.get_logger(__name__)

_CLINVAR_DB = "clinvar"
_RETMAX = 5
_CLINVAR_URL_TEMPLATE = "https://www.ncbi.nlm.nih.gov/clinvar/variation/{uid}/"


@router.post("/lookup_variant", response_model=LookupVariantOutput)
async def lookup_variant(payload: LookupVariantInput) -> LookupVariantOutput:
    client = get_ncbi_client()
    return await _resolve_variant(payload, client)


async def _resolve_variant(payload: LookupVariantInput, client: NCBIClient) -> LookupVariantOutput:
    search = await client.esearch(db=_CLINVAR_DB, term=payload.query, retmax=_RETMAX)
    _logger.debug("ncbi_esearch_response", query=payload.query)

    search_result = _get_dict(search, "esearchresult")
    idlist = _coerce_str_list(search_result.get("idlist"))
    total_hits = _coerce_total_hits(search_result.get("count"))

    if not idlist:
        return LookupVariantOutput(query=payload.query, records=[], total_hits=total_hits)

    summary = await client.esummary(db=_CLINVAR_DB, ids=idlist)
    _logger.debug("ncbi_esummary_response", query=payload.query, ids=idlist)

    records = _parse_summary(summary, idlist)
    return LookupVariantOutput(query=payload.query, records=records, total_hits=total_hits)


def _parse_summary(summary: dict[str, Any], idlist: list[str]) -> list[ClinVarRecord]:
    result_block = _get_dict(summary, "result")
    records: list[ClinVarRecord] = []
    for uid in idlist:
        entry = result_block.get(uid)
        if not isinstance(entry, dict):
            continue
        records.append(_parse_clinvar_entry(uid, entry))
    return records


def _parse_clinvar_entry(uid: str, entry: dict[str, Any]) -> ClinVarRecord:
    vcv_id_raw = entry.get("accession")
    vcv_id = vcv_id_raw if isinstance(vcv_id_raw, str) and vcv_id_raw else f"UID:{uid}"

    # --- gene_symbol: prefer top-level "genes" (modern shape), fall back to
    # variation_set[0]["genes"] (legacy shape).
    gene_symbol = _extract_first_gene_symbol(entry.get("genes"))
    if gene_symbol is None:
        variation_set = entry.get("variation_set")
        if isinstance(variation_set, list) and variation_set:
            first = variation_set[0]
            if isinstance(first, dict):
                gene_symbol = _extract_first_gene_symbol(first.get("genes"))

    # --- hgvs_canonical: variation_set[0].variation_name -> canonical_spdi ->
    # top-level title (split on " AND " and take first segment).
    hgvs_canonical: str | None = None
    variation_set = entry.get("variation_set")
    if isinstance(variation_set, list) and variation_set:
        first = variation_set[0]
        if isinstance(first, dict):
            name = first.get("variation_name")
            if isinstance(name, str) and name:
                hgvs_canonical = name
            else:
                spdi = first.get("canonical_spdi")
                if isinstance(spdi, str) and spdi:
                    hgvs_canonical = spdi
    if hgvs_canonical is None:
        title = entry.get("title")
        if isinstance(title, str) and title:
            head = title.split(" AND ", 1)[0].strip()
            if head:
                hgvs_canonical = head

    # --- classification / review_status / last_evaluated: prefer modern
    # germline_classification; fall back to legacy clinical_significance.
    classification: str | None = None
    review_status: str | None = None
    last_evaluated: str | None = None
    for key in ("germline_classification", "clinical_significance"):
        block = entry.get(key)
        if not isinstance(block, dict):
            continue
        desc = block.get("description")
        rs = block.get("review_status")
        le = block.get("last_evaluated")
        if classification is None and isinstance(desc, str) and desc:
            classification = desc
        if review_status is None and isinstance(rs, str) and rs:
            review_status = rs
        if last_evaluated is None and isinstance(le, str) and le:
            last_evaluated = le
        if classification is not None or review_status is not None or last_evaluated is not None:
            break

    return ClinVarRecord(
        vcv_id=vcv_id,
        hgvs_canonical=hgvs_canonical,
        gene_symbol=gene_symbol,
        classification=classification,
        review_status=review_status,
        last_evaluated=last_evaluated,
        raw_clinvar_url=_CLINVAR_URL_TEMPLATE.format(uid=uid),
    )


def _extract_first_gene_symbol(genes: Any) -> str | None:
    if not isinstance(genes, list) or not genes:
        return None
    for item in genes:
        if not isinstance(item, dict):
            continue
        sym = item.get("symbol")
        if isinstance(sym, str) and sym:
            return sym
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


def _coerce_total_hits(value: Any) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0
