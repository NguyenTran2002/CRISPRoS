"""POST /tools/lookup_uniprot_domains — UniProt domain/feature lookup."""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter
from uniprot_client import UniprotClient, get_uniprot_client

from shared.schemas.characterization import (
    LookupUniprotDomainsInput,
    LookupUniprotDomainsOutput,
    UniprotFeature,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)

_RELEVANT_FEATURE_TYPES = frozenset(
    {"Domain", "Region", "Repeat", "Active site", "Binding site", "Motif"}
)


@router.post("/lookup_uniprot_domains", response_model=LookupUniprotDomainsOutput)
async def lookup_uniprot_domains(
    payload: LookupUniprotDomainsInput,
) -> LookupUniprotDomainsOutput:
    client = get_uniprot_client()
    return await _resolve(payload, client)


async def _resolve(
    payload: LookupUniprotDomainsInput, client: UniprotClient
) -> LookupUniprotDomainsOutput:
    accession: str | None
    if payload.uniprot_id is not None and payload.uniprot_id.strip():
        accession = payload.uniprot_id.strip()
    else:
        assert payload.gene_symbol is not None  # validator guarantees this
        hit = await client.search_by_gene(payload.gene_symbol)
        if hit is None:
            return _empty_output()
        accession = _coerce_optional_str(hit.get("primaryAccession"))
        if accession is None:
            return _empty_output()

    entry = await client.fetch_entry(accession)
    if entry is None:
        return _empty_output()

    primary = _coerce_optional_str(entry.get("primaryAccession")) or accession
    recommended_name = _extract_recommended_name(entry)
    length = _extract_length(entry)
    domains = _extract_features(entry)

    features_at_position: list[UniprotFeature] | None = None
    if payload.protein_position is not None:
        features_at_position = [f for f in domains if f.start <= payload.protein_position <= f.end]

    _logger.debug("uniprot_domains_resolved", accession=primary, count=len(domains))
    return LookupUniprotDomainsOutput(
        uniprot_id=primary,
        recommended_name=recommended_name,
        length=length,
        domains=domains,
        features_at_position=features_at_position,
    )


def _empty_output() -> LookupUniprotDomainsOutput:
    return LookupUniprotDomainsOutput(
        uniprot_id=None,
        recommended_name=None,
        length=None,
        domains=[],
        features_at_position=None,
    )


def _extract_recommended_name(entry: dict[str, Any]) -> str | None:
    desc = _get_dict(entry, "proteinDescription")
    rec = _get_dict(desc, "recommendedName")
    full = _get_dict(rec, "fullName")
    return _coerce_optional_str(full.get("value"))


def _extract_length(entry: dict[str, Any]) -> int | None:
    seq = _get_dict(entry, "sequence")
    value = seq.get("length")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return None
    return None


def _extract_features(entry: dict[str, Any]) -> list[UniprotFeature]:
    raw = entry.get("features")
    if not isinstance(raw, list):
        return []
    out: list[UniprotFeature] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        feature_type = _coerce_optional_str(item.get("type"))
        if feature_type is None or feature_type not in _RELEVANT_FEATURE_TYPES:
            continue
        location = _get_dict(item, "location")
        start = _extract_position(location.get("start"))
        end = _extract_position(location.get("end"))
        if start is None or end is None:
            continue
        name = _coerce_optional_str(item.get("description"))
        evidence = _extract_first_evidence(item.get("evidences"))
        out.append(
            UniprotFeature(
                feature_type=feature_type,
                name=name,
                start=start,
                end=end,
                evidence=evidence,
            )
        )
    return out


def _extract_position(value: Any) -> int | None:
    if not isinstance(value, dict):
        return None
    raw = value.get("value")
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str):
        try:
            return int(raw)
        except ValueError:
            return None
    return None


def _extract_first_evidence(value: Any) -> str | None:
    if not isinstance(value, list):
        return None
    for item in value:
        if not isinstance(item, dict):
            continue
        code = item.get("evidenceCode")
        if isinstance(code, str) and code:
            return code
    return None


def _get_dict(obj: dict[str, Any], key: str) -> dict[str, Any]:
    value = obj.get(key)
    if isinstance(value, dict):
        return value
    return {}


def _coerce_optional_str(value: Any) -> str | None:
    if isinstance(value, str) and value:
        return value
    return None
