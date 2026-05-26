"""Local-sqlite client for the CRISPRoffT validated-off-target database.

Per `docs/resources-v1.2.md` §6 #11, CRISPRoffT
(ccsm.uth.edu/CRISPRoffT/) is a 3rd-party academic compendium of
experimentally measured CRISPR off-target events from the literature
(~245k rows in the upstream multi-species dump, ~228k human after the
``Assembly IN ('hg38','GRCh38')`` filter applied at load time by
``vendor/crispr_offt/load.py``). The upstream site exposes a search UI
but no documented REST API; the canonical operator path is
bulk-download + local sqlite index.

NOT internal QC, NOT gold-layer data. The provenance is whatever assay
the original paper used (GUIDE-seq, CIRCLE-seq, DISCOVER-seq, etc.) —
surfaced via the ``detection_technique`` and ``source_pmid`` fields on
every entry so the orchestrator (and downstream consumers) can weigh
the prior accordingly.

When the database file at ``CRISPR_OFFT_DB_PATH`` is missing OR the
``off_targets`` table is empty, the client returns an empty entry list
with ``notes=["crispr_offt_db_unavailable"]``. Callers (and ultimately
the orchestrator) treat that as "no empirical prior available," not
as an error.

Public surface
--------------
* ``lookup(spacer, target_gene=None, cell_type=None) -> {"entries": [...],
  "total_db_hits": int, "notes": [...]}``. Returns up to 500 entries.
  Each entry surfaces detection technique, source PMID,
  ``is_experimentally_validated``, ``identity`` (CRISPRoffT 'ON'/'OFF'
  classification), ``mismatches``, and ``bulges``.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Any

import structlog

_logger = structlog.get_logger(__name__)

_DEFAULT_DB_PATH = "/data/crispr_offt.sqlite"
_MAX_ROWS = 500

_BASE_QUERY = """
SELECT off_target_sequence, chrom, pos, detection_technique,
       cell_type, target_gene, source_pmid, is_experimentally_validated,
       identity, mismatches, bulges
FROM off_targets
WHERE spacer = ?
"""

_COUNT_QUERY = "SELECT COUNT(*) FROM off_targets WHERE spacer = ?"


def _db_path() -> str:
    return os.environ.get("CRISPR_OFFT_DB_PATH", _DEFAULT_DB_PATH)


def _table_has_rows(conn: sqlite3.Connection) -> bool:
    cur = conn.execute("SELECT 1 FROM off_targets LIMIT 1")
    return cur.fetchone() is not None


def lookup(
    spacer: str,
    *,
    target_gene: str | None = None,
    cell_type: str | None = None,
) -> dict[str, Any]:
    """Look up validated off-targets for a spacer in the local sqlite index.

    Returns a dict shaped for direct conversion into
    `LookupValidatedOffTargetsOutput`:
        {"entries": list[dict], "total_db_hits": int, "notes": list[str]}.
    """
    db_path = _db_path()
    if not os.path.exists(db_path):
        _logger.debug("crispr_offt_db_missing", path=db_path)
        return {
            "entries": [],
            "total_db_hits": 0,
            "notes": ["crispr_offt_db_unavailable"],
        }

    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            try:
                has_rows = _table_has_rows(conn)
            except sqlite3.OperationalError:
                # Table missing or schema mismatch — surface as unavailable.
                _logger.debug("crispr_offt_db_schema_missing", path=db_path)
                return {
                    "entries": [],
                    "total_db_hits": 0,
                    "notes": ["crispr_offt_db_unavailable"],
                }

            if not has_rows:
                return {
                    "entries": [],
                    "total_db_hits": 0,
                    "notes": ["crispr_offt_db_unavailable"],
                }

            # Total hits for this spacer (independent of optional filters).
            total = int(conn.execute(_COUNT_QUERY, (spacer,)).fetchone()[0])

            query = _BASE_QUERY
            params: list[Any] = [spacer]
            if target_gene is not None:
                query += " AND target_gene = ?"
                params.append(target_gene)
            if cell_type is not None:
                query += " AND cell_type = ?"
                params.append(cell_type)
            query += " LIMIT ?"
            params.append(_MAX_ROWS)

            rows = conn.execute(query, params).fetchall()
    except sqlite3.DatabaseError as exc:
        _logger.warning("crispr_offt_db_error", path=db_path, error=str(exc))
        return {
            "entries": [],
            "total_db_hits": 0,
            "notes": ["crispr_offt_db_unavailable"],
        }

    entries = [_row_to_entry(row) for row in rows]
    return {"entries": entries, "total_db_hits": total, "notes": []}


def _row_to_entry(row: sqlite3.Row) -> dict[str, Any]:
    keys = row.keys()
    identity = row["identity"] if "identity" in keys else None
    mismatches = row["mismatches"] if "mismatches" in keys else None
    bulges = row["bulges"] if "bulges" in keys else None
    return {
        "off_target_sequence": row["off_target_sequence"],
        "chrom": row["chrom"],
        "pos": row["pos"],
        "detection_technique": row["detection_technique"] or "unknown",
        "cell_type": row["cell_type"],
        "source_pmid": row["source_pmid"],
        "is_experimentally_validated": bool(row["is_experimentally_validated"]),
        "identity": identity,
        "mismatches": mismatches,
        "bulges": bulges,
    }
