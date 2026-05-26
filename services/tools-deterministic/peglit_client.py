"""Minimal pegLIT-style epegRNA linker designer.

Background
----------
pegLIT (Nelson 2022, github.com/sshen8/peglit) designs short structured
linkers between the pegRNA 3' extension and the structural motif
(`tevopreQ1`, `mpknot`, or the standard `sgRNA_F+E` scaffold) so that
the motif does not fold into / pair with the PBS+RT template — which
would block reverse transcription.

PyPI verification at v1 author-time (2026-05-12): `pip index versions
peglit` returns 404. pegLIT is NOT distributed on PyPI; upstream
install is `git clone` + `pip install -e .`. ViennaRNA is the
underlying folding engine and is available via apt (`vienna-rna`) or
conda (`viennarna`) but not pip on most platforms.

v1 posture (Path B — minimal subset)
------------------------------------
The Path-A vendor option (clone upstream + ship in the image) was not
executable at Stage 2 author-time: the development sandbox blocks
fresh clones of arbitrary git URLs, and the upstream package is not
pinned on PyPI. v1 therefore implements a small, deterministic subset
of pegLIT's enumeration + scoring logic in pure Python:

  1. Enumerate `_N_CANDIDATES` random linker sequences of the requested
     length, using a fixed RNG seed for reproducibility.
  2. For each candidate, invoke RNAfold (subprocess; ViennaRNA's
     standard CLI) on the concatenation `extension + linker + motif_3prime`.
     The motif's 3' anchor sequence is hard-coded per `scaffold`.
  3. Parse the dot-bracket structure and MFE from RNAfold stdout.
  4. Flag a structural clash if any base inside the PBS+RT region
     (the supplied `extension`) is base-paired with anything OUTSIDE
     that region — i.e., the motif is engaging the RT template, which
     pegLIT's purpose is to prevent.
  5. Return up to 20 candidates sorted by MFE ascending (more-negative
     MFE first = more thermodynamically stable structure).

Every response from the route attaches a `v1_fallback_implementation`
note to flag the placeholder origin to downstream callers, matching
the Path-B convention used across Stage-2.

Error contract
--------------
RNAfold returning a non-zero exit code raises
`shared.errors.RemoteDispatchError(tool_name="rnafold", ...)`. Missing
RNAfold on PATH (`FileNotFoundError` from subprocess) is recoverable:
the wrapper returns an empty candidate list with an
`rnafold_not_installed` note, matching the placeholder-binary
behavior of `crispritz_client`.

Public surface
--------------
* `design_linker_candidates(payload) -> {"candidates": [...], "notes": [...]}`.
"""

from __future__ import annotations

import os
import random
import re
import subprocess
from typing import Any

import structlog

from shared.errors import RemoteDispatchError

_logger = structlog.get_logger(__name__)

_TOOL_NAME = "rnafold"

# Hard-coded motif 3' anchor sequences (truncated; representative of the
# motif's secondary structure for clash detection purposes). These are
# placeholders for v1 — the full motif geometry is reproduced by RNAfold's
# folding of the full pegRNA in the production pegLIT pipeline.
_MOTIF_3PRIME: dict[str, str] = {
    "sgRNA_F+E": "",  # F+E adds nothing 3' of the extension
    "tevopreQ1": "CGCGGTTCTATCTAGTTACGCGTTAAACCAACTAGAA",
    "mpknot": "CCGGAAGGCGUUUUAAACGCCUUCCGG",
}

_DEFAULT_BIN = "RNAfold"
_DEFAULT_N_CANDIDATES = 12
_MAX_CANDIDATES = 20
_RNG_SEED = 20260512


def _rnafold_bin() -> str:
    return os.environ.get("RNAFOLD_BIN", _DEFAULT_BIN)


def design_linker_candidates(payload: dict[str, Any]) -> dict[str, Any]:
    """Enumerate, fold, and rank linker candidates.

    `payload`: `{pegrna_3prime_extension, scaffold, linker_length}`.

    Returns `{"candidates": [...], "notes": [...]}` shaped for direct
    insertion into `DesignEpegrnaLinkerOutput`.
    """
    extension = payload["pegrna_3prime_extension"].upper().replace("U", "T")
    scaffold = payload["scaffold"]
    linker_length = int(payload["linker_length"])

    motif_anchor = _MOTIF_3PRIME.get(scaffold, "")
    rng = random.Random(_RNG_SEED)

    notes: list[str] = ["v1_fallback_implementation"]

    candidates: list[dict[str, Any]] = []
    for _ in range(_DEFAULT_N_CANDIDATES):
        linker = "".join(rng.choices("ACGT", k=linker_length))
        full_ext = extension + linker
        rna_input = (full_ext + motif_anchor).replace("T", "U")
        try:
            structure, mfe = _run_rnafold(rna_input)
        except FileNotFoundError:
            _logger.warning("rnafold_missing")
            return {
                "candidates": [],
                "notes": notes + ["rnafold_not_installed"],
            }
        clash = _detect_clash(structure, pbs_rt_len=len(extension))
        candidates.append(
            {
                "linker": linker,
                "full_3prime_extension_with_linker": full_ext,
                "predicted_structure": structure,
                "mfe_kcal_per_mol": mfe,
                "has_structural_clash": clash,
            }
        )

    candidates.sort(key=lambda c: c["mfe_kcal_per_mol"])
    candidates = candidates[:_MAX_CANDIDATES]
    return {"candidates": candidates, "notes": notes}


# ---------------------------------------------------------------------------
# RNAfold subprocess + parsing


_MFE_RE = re.compile(r"^(?P<structure>[().]+)\s+\(\s*(?P<mfe>-?\d+\.\d+)\)\s*$")


def _run_rnafold(sequence: str) -> tuple[str, float]:
    """Invoke RNAfold and parse its second-line output.

    RNAfold's default stdout for a single sequence is:
        line 0: the input sequence
        line 1: '<dot-bracket-structure> ( <mfe> )'

    Raises FileNotFoundError if the binary is absent (caller handles);
    raises RemoteDispatchError on non-zero exit or unparseable stdout.
    """
    bin_name = _rnafold_bin()
    completed = subprocess.run(
        [bin_name, "--noPS"],
        input=sequence + "\n",
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RemoteDispatchError(
            tool_name=_TOOL_NAME,
            endpoint_url=bin_name,
            status_code=completed.returncode,
            body_excerpt=(completed.stderr or completed.stdout).strip()[:500],
        )
    lines = [ln.strip() for ln in completed.stdout.splitlines() if ln.strip()]
    if len(lines) < 2:
        raise RemoteDispatchError(
            tool_name=_TOOL_NAME,
            endpoint_url=bin_name,
            status_code=completed.returncode,
            body_excerpt=f"RNAfold output too short: {completed.stdout!r}",
        )
    match = _MFE_RE.match(lines[1])
    if not match:
        raise RemoteDispatchError(
            tool_name=_TOOL_NAME,
            endpoint_url=bin_name,
            status_code=completed.returncode,
            body_excerpt=f"unparseable RNAfold line: {lines[1]!r}",
        )
    return match.group("structure"), float(match.group("mfe"))


# ---------------------------------------------------------------------------
# Structural-clash detection


def _detect_clash(structure: str, *, pbs_rt_len: int) -> bool:
    """Return True if any base inside the PBS+RT region is paired with a
    base outside that region.

    A "(" at index i pairs with the matching ")" at the index produced by
    a standard balanced-paren walk. The PBS+RT region occupies indices
    [0, pbs_rt_len). A clash means there is at least one pairing
    (i, j) with i < pbs_rt_len <= j.

    The linker itself (immediately 3' of the extension) plus the motif
    anchor make up the OUTSIDE region; pairings entirely within the
    extension (e.g., a hairpin in the PBS) are NOT clashes — pegLIT's
    concern is specifically scaffold-vs-extension interaction.
    """
    stack: list[int] = []
    for i, ch in enumerate(structure):
        if ch == "(":
            stack.append(i)
        elif ch == ")":
            if not stack:
                continue  # malformed; ignore
            j = stack.pop()
            # j < i. Clash iff j is inside PBS+RT and i is outside.
            if j < pbs_rt_len <= i:
                return True
    return False
