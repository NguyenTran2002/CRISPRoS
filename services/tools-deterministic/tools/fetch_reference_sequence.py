"""POST /tools/fetch_reference_sequence — NCBI E-utils efetch (nuccore)."""

from __future__ import annotations

import structlog
from fastapi import APIRouter, HTTPException
from ncbi_client import NCBIClient, get_ncbi_client

from shared.errors import RemoteDispatchError
from shared.schemas.resolution import (
    FetchReferenceSequenceInput,
    FetchReferenceSequenceOutput,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)

_NUCCORE_DB = "nuccore"
_MAX_WINDOW = 100_000
_VALID_BASES = set("ACGTN")
_NCBI_EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


@router.post("/fetch_reference_sequence", response_model=FetchReferenceSequenceOutput)
async def fetch_reference_sequence(
    payload: FetchReferenceSequenceInput,
) -> FetchReferenceSequenceOutput:
    if payload.end < payload.start:
        raise HTTPException(
            status_code=422,
            detail=f"end ({payload.end}) must be >= start ({payload.start})",
        )
    window = payload.end - payload.start + 1
    if window > _MAX_WINDOW:
        raise HTTPException(
            status_code=422,
            detail=f"requested window ({window} nt) exceeds {_MAX_WINDOW} nt cap",
        )

    client = get_ncbi_client()
    return await _fetch(payload, client, window)


async def _fetch(
    payload: FetchReferenceSequenceInput,
    client: NCBIClient,
    window: int,
) -> FetchReferenceSequenceOutput:
    strand_param = 1 if payload.strand == "+" else 2
    fasta = await client.efetch(
        db=_NUCCORE_DB,
        ids=[payload.accession],
        rettype="fasta",
        retmode="text",
        seq_start=payload.start,
        seq_stop=payload.end,
        strand=strand_param,
    )
    _logger.debug(
        "efetch_response",
        accession=payload.accession,
        start=payload.start,
        end=payload.end,
        strand=payload.strand,
    )
    sequence = _parse_fasta(fasta)

    invalid = [ch for ch in sequence if ch not in _VALID_BASES]
    if invalid:
        raise RemoteDispatchError(
            tool_name="ncbi_client",
            endpoint_url=_NCBI_EFETCH_URL,
            status_code=None,
            body_excerpt=f"unexpected non-ACGTN characters in sequence: {sequence[:80]}",
        )

    if len(sequence) != window:
        raise RemoteDispatchError(
            tool_name="ncbi_client",
            endpoint_url=_NCBI_EFETCH_URL,
            status_code=None,
            body_excerpt=(
                f"sequence length mismatch: expected {window} nt, got {len(sequence)} nt"
            ),
        )

    return FetchReferenceSequenceOutput(
        accession=payload.accession,
        start=payload.start,
        end=payload.end,
        strand=payload.strand,
        sequence=sequence,
    )


def _parse_fasta(fasta: str) -> str:
    lines = fasta.splitlines()
    body_lines = [line for line in lines if not line.startswith(">")]
    return "".join(body_lines).strip().upper()
