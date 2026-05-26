"""Subprocess wrapper around the CRISPRitz binary.

CRISPRitz (Pinello lab, github.com/pinellolab/CRISPRitz) is an end-to-end
variant-aware off-target search tool. Per `docs/resources-v1.2.md` §6 #3,
v1 invokes the upstream `crispritz.py search` CLI as a subprocess and
parses its `.targets.txt` TSV output.

PyPI verification at v1 author-time (2026-05-12): `crispritz` is NOT
distributed on PyPI (`pip index versions crispritz` 404s). The upstream
install path is conda
(`conda install -c bioconda crispritz`) or build-from-source. The
Dockerfile reflects this: a bioconda layer would be required for the
real install, but `tools-deterministic` ships with a *placeholder index*
at `/data/grch38_index_placeholder`. When the configured genome index
points at that placeholder path the client short-circuits, never
invokes subprocess, and returns an empty result with a structured note.
Same pattern as the Path-B placeholders elsewhere in the codebase
(see `services/tools-ml/vendor/deepbe/SOURCE_COMMIT`).

Error contract
--------------
Subprocess failures (non-zero exit code) raise
`shared.errors.RemoteDispatchError(tool_name="crispritz", ...)`. Missing
binary on PATH is recoverable: the wrapper returns an empty result with
a `v1_placeholder_crispritz_not_installed` note rather than raising, so
callers in the orchestrator can degrade gracefully when CRISPRitz is
absent (e.g., on developer laptops without the bioconda layer).

Public surface
--------------
* `call_crispritz_search(payload)` — sync wrapper; callers in async
  handlers should wrap with `asyncio.to_thread` so the CRISPRitz fork
  does not block the FastAPI event loop. Returns
  `{"sites": [...], "notes": [...]}` where each site dict matches the
  `OffTargetSite` schema.
* `PLACEHOLDER_INDEX_PATH` — the path the Dockerfile bakes when no real
  GRCh38 index is mounted; tests assert against this constant.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import structlog

from shared.errors import RemoteDispatchError

_logger = structlog.get_logger(__name__)

_TOOL_NAME = "crispritz"

PLACEHOLDER_INDEX_PATH = "/data/grch38_index_placeholder"
_DEFAULT_INDEX_PATH = "/data/grch38_index"
_DEFAULT_BIN = "crispritz.py"

_TSV_HEADER_FIRST_FIELD = "Bulge type"


def _genome_index_path() -> str:
    return os.environ.get("CRISPRITZ_GENOME_INDEX", _DEFAULT_INDEX_PATH)


def _crispritz_bin() -> str:
    return os.environ.get("CRISPRITZ_BIN", _DEFAULT_BIN)


def call_crispritz_search(payload: dict[str, Any]) -> dict[str, Any]:
    """Run CRISPRitz search for one guide and parse the output TSV.

    `payload` shape: `{spacer, pam, max_mismatches, max_dna_bulges,
    max_rna_bulges}`.

    Returns a dict shaped `{"sites": [...], "notes": [...]}` ready for
    insertion into `SearchOffTargetsCrispritzOutput`.
    """
    spacer = payload["spacer"]
    pam = payload["pam"]
    max_mismatches = int(payload.get("max_mismatches", 4))
    max_dna_bulges = int(payload.get("max_dna_bulges", 1))
    max_rna_bulges = int(payload.get("max_rna_bulges", 1))

    index_path = _genome_index_path()
    if index_path == PLACEHOLDER_INDEX_PATH:
        _logger.debug("crispritz_placeholder_mode", index=index_path)
        return {"sites": [], "notes": ["placeholder_index_active"]}

    with tempfile.TemporaryDirectory(prefix="crispritz_") as tmp:
        tmp_path = Path(tmp)
        pam_file = tmp_path / "pam.txt"
        guide_file = tmp_path / "guide.txt"
        output_prefix = str(tmp_path / "result")

        # PAM file format per CRISPRitz docs: "<PAM_SEQUENCE_WITH_NS> <PAM_LENGTH>"
        # where the spacer is encoded as Ns (length = spacer length) and the
        # PAM follows. Example for 20-nt spacer + NGG: "NNNNNNNNNNNNNNNNNNNNNGG 3".
        spacer_n = "N" * len(spacer)
        pam_file.write_text(f"{spacer_n}{pam.upper()} {len(pam)}\n")
        guide_file.write_text(f"{spacer}{'N' * len(pam)}\n")

        bin_name = _crispritz_bin()
        argv = [
            bin_name,
            "search",
            index_path,
            str(pam_file),
            str(guide_file),
            output_prefix,
            "-mm",
            str(max_mismatches),
            "-bDNA",
            str(max_dna_bulges),
            "-bRNA",
            str(max_rna_bulges),
            # crispritz 2.6.6+ requires an output-type selector. -r emits
            # the off-targets list only (the `.targets.txt` file the
            # downstream parser reads). Without this flag, the wrapper
            # exits 0 with "Please select an output" to stdout and no
            # output file is written → the parser sees an empty result
            # and returns `notes=['no_targets_file_emitted']`. Surfaced
            # 2026-05-25 verifying the arm64 GRCh38 index.
            "-r",
        ]
        _logger.debug("crispritz_invoke", argv=argv)

        try:
            completed = subprocess.run(
                argv,
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError as exc:
            _logger.warning("crispritz_binary_missing", bin=bin_name, error=str(exc))
            return {
                "sites": [],
                "notes": ["v1_placeholder_crispritz_not_installed"],
            }
        except OSError as exc:  # pragma: no cover -- defensive
            raise RemoteDispatchError(
                tool_name=_TOOL_NAME,
                endpoint_url=bin_name,
                status_code=None,
                body_excerpt=f"CRISPRitz invocation failed: {exc}",
            ) from exc

        if completed.returncode != 0:
            raise RemoteDispatchError(
                tool_name=_TOOL_NAME,
                endpoint_url=bin_name,
                status_code=completed.returncode,
                body_excerpt=(completed.stderr or completed.stdout).strip()[:500],
            )

        targets_path = Path(output_prefix + ".targets.txt")
        if not targets_path.exists():
            # No matches at all — emit empty result with note.
            return {"sites": [], "notes": ["no_targets_file_emitted"]}

        sites = _parse_targets_tsv(targets_path.read_text())
        sites.sort(key=lambda s: s["mismatches"])
        return {"sites": sites, "notes": []}


def _parse_targets_tsv(tsv: str) -> list[dict[str, Any]]:
    """Parse a CRISPRitz `.targets.txt` TSV into a list of site dicts.

    Columns (per CRISPRitz 2.6.6 output, 10 columns):
        Bulge type | Crispr | DNA | Chromosome | Position |
        Cluster Position | Direction | Mismatches | Bulge Size | Total

    Older CRISPRitz versions emitted an 11th `PAM gen` column with the
    observed PAM at the match site. 2.6.6 dropped it; the PAM is now
    derived from the trailing chars of the DNA column (length = count
    of trailing Ns in the Crispr/crRNA column, which encodes PAM slots
    as Ns). The parser accepts both formats — if cols[10] is present,
    it is used directly; otherwise it is derived.

    `Bulge type` is one of {X, DNA, RNA}; X = no bulge.
    `Direction` is "+" / "-".
    `DNA` column contains the off-target site sequence including PAM
    (and a "-" character where a DNA bulge sits). We split the trailing
    PAM.
    """
    out: list[dict[str, Any]] = []
    for line in tsv.splitlines():
        line = line.rstrip("\n")
        if not line:
            continue
        cols = line.split("\t")
        if len(cols) < 10:
            continue
        # Skip header row (CRISPRitz prints column names first). The
        # first column of a data row is one of {X, DNA, RNA}; we
        # disambiguate by matching the literal header string exactly.
        if cols[0].strip() == _TSV_HEADER_FIRST_FIELD:
            continue
        try:
            bulge_type = cols[0].strip()
            crispr_query = cols[1].strip()
            dna_site = cols[2].strip()
            chrom = cols[3].strip()
            pos = int(cols[4].strip())
            direction = cols[6].strip()
            mismatches = int(cols[7].strip())
            bulge_size = int(cols[8].strip())
        except (ValueError, IndexError):
            continue

        # PAM: use explicit 11th column if present (legacy CRISPRitz),
        # else derive from trailing chars of DNA based on count of
        # trailing Ns in the crRNA query column (current CRISPRitz 2.6.6).
        if len(cols) >= 11 and cols[10].strip():
            pam_observed = cols[10].strip()
        else:
            n_pam = len(crispr_query) - len(crispr_query.rstrip("N"))
            if n_pam <= 0 or n_pam >= len(dna_site):
                continue  # can't derive PAM — skip the row
            pam_observed = dna_site[-n_pam:]

        if direction not in ("+", "-"):
            continue

        if dna_site.endswith(pam_observed):
            sequence = dna_site[: -len(pam_observed)]
        else:  # pragma: no cover -- defensive
            sequence = dna_site

        dna_bulges = bulge_size if bulge_type == "DNA" else 0
        rna_bulges = bulge_size if bulge_type == "RNA" else 0

        out.append(
            {
                "chrom": chrom,
                "pos": pos,
                "strand": direction,
                "sequence": sequence,
                "pam": pam_observed,
                "mismatches": mismatches,
                "dna_bulges": dna_bulges,
                "rna_bulges": rna_bulges,
            }
        )
    return out
