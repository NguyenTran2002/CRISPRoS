"""POST /tools/design_prime_edit — rule-based pegRNA enumeration.

Phase-5 design tool for the prime-editing strategy class. v1 implementation
takes Path B from the Stage-2 plan: an in-house minimal subset of
PrimeDesign's enumeration logic, because the upstream `primedesign` package
from the Pinello lab (github.com/pinellolab/PrimeDesign) is not currently
distributed on PyPI as of 2026-05.

Algorithm (per Anzalone et al., *Nature* 576:149-157, 2019; Hsu 2021;
PrimeDesign docs):

  1. Parse `target_variant_hgvs` into transcript, position, ref, alt.
     v1 fallback supports point substitutions only (`c.<pos><ref>><alt>`);
     indels return an empty list with `note="indels_not_supported_in_v1_fallback"`.

  2. Fetch a reference window around the variant. The actual fetch is
     delegated to `_fetch_context_window(...)`, a module-level seam that
     tests monkeypatch. The v1 default implementation raises
     `_GenomicResolverUnavailable`; the route catches that and returns
     `pegrnas=[]` with `note="v1_fallback_no_genomic_resolver_available"`.

  3. Enumerate candidate protospacers: scan both strands of the window
     for NGG PAMs within +/- 20 nt of the edited base. The 20-nt spacer
     is the segment 5' of the PAM on the protospacer strand. Cas9-PE
     nicks 3 nt upstream of the PAM (between protospacer positions 17
     and 18).

  4. For each candidate spacer, build:
       - PBS = 13 nt immediately 5' of the nick on the protospacer strand,
         oriented 3' -> 5' (it primes off the non-nicked strand).
       - RT template = 13 nt of post-nick sequence on the protospacer
         strand, with the desired edit substituted at the variant offset.

  5. Sort candidates by nick-to-edit distance ascending (closer edits
     score higher per Anzalone 2019), return up to 20.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

import structlog
from fastapi import APIRouter

from shared.schemas.design import (
    DesignPrimeEditInput,
    DesignPrimeEditOutput,
    PegRna,
)

router = APIRouter()
_logger = structlog.get_logger(__name__)


# ----- public algorithm constants -------------------------------------------

DEFAULT_PBS_LEN = 13
DEFAULT_RT_LEN = 13
WINDOW_HALF = 40  # nt to fetch on each side of the variant
MAX_PEGRNAS = 20
# Cas9 nicks 3 nt upstream of the PAM on the protospacer strand;
# i.e., between spacer positions 17 and 18 (1-based).
NICK_OFFSET_FROM_PAM = 3

_DNA_COMPLEMENT = str.maketrans("ACGT", "TGCA")

_HGVS_POINT_RE = re.compile(
    r"^(?P<transcript>[A-Z]+_\d+(?:\.\d+)?):"
    r"(?P<region>[cgmn])\.(?P<pos>\d+)"
    r"(?P<ref>[ACGT])>(?P<alt>[ACGT])$",
    flags=re.IGNORECASE,
)


class _GenomicResolverUnavailable(Exception):
    """Raised by the default _fetch_context_window seam (v1 fallback path).

    Production rollouts will replace this with a real resolver (NCBI VRS,
    HGVS->VCF via E-utils, or transcript-aware lookup). Tests monkeypatch
    the seam directly and don't hit this path.
    """


@dataclass(frozen=True)
class _ContextWindow:
    """A reference window around a variant position.

    `sequence` is the genomic '+' strand of length ~ 2 * WINDOW_HALF + 1,
    uppercase ACGT. `variant_offset` is the 0-based index into `sequence`
    at which the edit lands. `ref_allele` and `alt_allele` are single
    nucleotides on the '+' strand.
    """

    sequence: str
    variant_offset: int
    ref_allele: str
    alt_allele: str


@dataclass(frozen=True)
class _ParsedHgvs:
    transcript: str
    region: Literal["c", "g", "m", "n"]
    position: int
    ref: str
    alt: str
    is_indel: bool


def _fetch_context_window(
    hgvs: _ParsedHgvs, gene_symbol: str
) -> _ContextWindow:  # pragma: no cover - seam, default raises
    """Module-level fetch seam. v1 default raises; tests monkeypatch."""
    raise _GenomicResolverUnavailable(
        "v1 fallback PrimeDesign has no genomic resolver; "
        "monkeypatch _fetch_context_window in tests or supply a resolver."
    )


@router.post("/design_prime_edit", response_model=DesignPrimeEditOutput)
async def design_prime_edit(payload: DesignPrimeEditInput) -> DesignPrimeEditOutput:
    parsed = _parse_hgvs(payload.target_variant_hgvs)
    if parsed is None:
        return _empty(
            payload,
            note="unrecognized_hgvs_format_in_v1_fallback",
        )
    if parsed.is_indel:
        return _empty(payload, note="indels_not_supported_in_v1_fallback")

    try:
        window = _fetch_context_window(parsed, payload.gene_symbol)
    except _GenomicResolverUnavailable:
        return _empty(payload, note="v1_fallback_no_genomic_resolver_available")

    pegrnas = _enumerate_pegrnas(window)
    if not pegrnas:
        return _empty(
            payload,
            note="no_NGG_protospacer_within_window_of_variant",
        )
    pegrnas.sort(key=lambda p: p.nick_to_edit_distance)
    pegrnas = pegrnas[:MAX_PEGRNAS]

    _logger.debug(
        "design_prime_edit_done",
        gene_symbol=payload.gene_symbol,
        hgvs=payload.target_variant_hgvs,
        candidates=len(pegrnas),
    )
    return DesignPrimeEditOutput(
        target_variant_hgvs=payload.target_variant_hgvs,
        gene_symbol=payload.gene_symbol,
        pegrnas=pegrnas,
        note="v1_fallback_implementation",
    )


def _empty(payload: DesignPrimeEditInput, *, note: str) -> DesignPrimeEditOutput:
    return DesignPrimeEditOutput(
        target_variant_hgvs=payload.target_variant_hgvs,
        gene_symbol=payload.gene_symbol,
        pegrnas=[],
        note=note,
    )


def _parse_hgvs(hgvs: str) -> _ParsedHgvs | None:
    match = _HGVS_POINT_RE.match(hgvs.strip())
    if match:
        return _ParsedHgvs(
            transcript=match.group("transcript"),
            region=match.group("region").lower(),  # type: ignore[arg-type]
            position=int(match.group("pos")),
            ref=match.group("ref").upper(),
            alt=match.group("alt").upper(),
            is_indel=False,
        )
    # Detect indel-style HGVS (del, ins, dup, delins). We return a sentinel
    # rather than None so the route can emit the v1-not-supported note.
    if any(token in hgvs.lower() for token in ("del", "ins", "dup")):
        return _ParsedHgvs(
            transcript="",
            region="c",
            position=0,
            ref="",
            alt="",
            is_indel=True,
        )
    return None


def _reverse_complement(seq: str) -> str:
    return seq.translate(_DNA_COMPLEMENT)[::-1]


def _enumerate_pegrnas(window: _ContextWindow) -> list[PegRna]:
    """Scan both strands of the window for NGG PAMs near the variant."""
    out: list[PegRna] = []
    pos = window.variant_offset
    seq = window.sequence

    # The edited sequence on the '+' strand:
    edited_plus = seq[:pos] + window.alt_allele + seq[pos + 1 :]

    # Build candidates on the '+' strand. For each NGG PAM at indices
    # (i, i+1, i+2), the spacer is seq[i-20 : i] and the nick site (in
    # genomic + coordinates) is between i-NICK_OFFSET_FROM_PAM-1 and
    # i-NICK_OFFSET_FROM_PAM (i.e., between spacer positions 17 and 18,
    # which is 3 nt 5' of the PAM).
    for i in range(20, len(seq) - 2):
        if seq[i + 1] == "G" and seq[i + 2] == "G":
            spacer = seq[i - 20 : i]
            pam = seq[i : i + 3]
            if not _is_clean_dna(spacer) or not _is_clean_dna(pam):
                continue
            nick_pos = i - NICK_OFFSET_FROM_PAM  # 0-based genomic + index of base 3' of nick
            distance = pos - nick_pos
            # Edit must be 3' of the nick (positive distance) and within
            # the RT template length window.
            if distance < 1 or distance > DEFAULT_RT_LEN:
                continue
            pbs = seq[nick_pos - DEFAULT_PBS_LEN : nick_pos]
            rt_unedited = edited_plus[nick_pos : nick_pos + DEFAULT_RT_LEN]
            if len(pbs) != DEFAULT_PBS_LEN or len(rt_unedited) != DEFAULT_RT_LEN:
                continue
            # The 3' extension that the pegRNA scaffold carries is the
            # reverse-complement of (RT_template + PBS) on the protospacer
            # strand. For + strand spacers, the extension reads 3'->5' as:
            # rev_comp(RT) + rev_comp(PBS).
            extension = _reverse_complement(rt_unedited) + _reverse_complement(pbs)
            edit_position_in_rt = distance - 1  # 0-based
            out.append(
                PegRna(
                    spacer=spacer,
                    pbs=_reverse_complement(pbs),
                    rt_template=_reverse_complement(rt_unedited),
                    full_extension=extension,
                    pam=pam,
                    strand="+",
                    edit_position_in_rt=edit_position_in_rt,
                    nick_to_edit_distance=distance,
                )
            )

    # '-' strand candidates: take the reverse complement of the window.
    rc_seq = _reverse_complement(seq)
    rc_edited = _reverse_complement(edited_plus)
    rc_variant_offset = len(seq) - 1 - pos
    for i in range(20, len(rc_seq) - 2):
        if rc_seq[i + 1] == "G" and rc_seq[i + 2] == "G":
            spacer = rc_seq[i - 20 : i]
            pam = rc_seq[i : i + 3]
            if not _is_clean_dna(spacer) or not _is_clean_dna(pam):
                continue
            nick_pos = i - NICK_OFFSET_FROM_PAM
            distance = rc_variant_offset - nick_pos
            if distance < 1 or distance > DEFAULT_RT_LEN:
                continue
            pbs = rc_seq[nick_pos - DEFAULT_PBS_LEN : nick_pos]
            rt_unedited = rc_edited[nick_pos : nick_pos + DEFAULT_RT_LEN]
            if len(pbs) != DEFAULT_PBS_LEN or len(rt_unedited) != DEFAULT_RT_LEN:
                continue
            extension = _reverse_complement(rt_unedited) + _reverse_complement(pbs)
            edit_position_in_rt = distance - 1
            out.append(
                PegRna(
                    spacer=spacer,
                    pbs=_reverse_complement(pbs),
                    rt_template=_reverse_complement(rt_unedited),
                    full_extension=extension,
                    pam=pam,
                    strand="-",
                    edit_position_in_rt=edit_position_in_rt,
                    nick_to_edit_distance=distance,
                )
            )

    return out


def _is_clean_dna(seq: str) -> bool:
    return all(b in "ACGT" for b in seq)
