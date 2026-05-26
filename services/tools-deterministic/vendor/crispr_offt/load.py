"""Operator loader: populate the local CRISPRoffT sqlite index from the
upstream bulk dump (ccsm.uth.edu/CRISPRoffT/, file
``allframe_update_addEpige.txt`` — 51-column TSV, ~245k rows multi-species).

Behavior:
  * Reads the TSV with csv.DictReader (delimiter='\\t').
  * Filters to human at load time: skips any row whose Assembly column
    is not in {'hg38','GRCh38'} (case-insensitive).
  * Skips rows with an empty Protospacer_sequence (the primary lookup key).
  * Initializes the schema itself (DROP TABLE IF EXISTS + CREATE);
    re-runs are idempotent.
  * Batch inserts via executemany (chunk=5000) for throughput.
  * Prints progress every 50k input rows + a final count.

The output sqlite mirrors ``vendor/crispr_offt/SCHEMA.sql`` (which is
documentation only — this loader is self-contained).

Usage::

    python services/tools-deterministic/vendor/crispr_offt/load.py \\
        --input data/crispr_offt/allframe_update_addEpige.txt \\
        --output data/crispr_offt/crispr_offt.sqlite

Column mapping (1-indexed source positions → sqlite column):
  * 24 Protospacer_sequence       → spacer                       (lookup key)
  * 45 Sequence_show OR 23 Target_sequence → off_target_sequence
  * 39 chr                        → chrom
  * 40 start                      → pos (int; None if non-numeric)
  *  1 Technology                 → detection_technique
  *  6 Source                     → cell_type
  * 28 Gene_symbol OR 43 Gene_OR_Locus → target_gene
  *  2 PMID                       → source_pmid (str)
  * 33 Validation ('TRUE'/'FALSE')→ is_experimentally_validated (0/1)
  * 34 Identity ('ON'/'OFF')      → identity
  * 35 Mismach (sic; integer str) → mismatches (int|None)
  * 36 Bulge (integer str)        → bulges (int|None)
"""

from __future__ import annotations

import argparse
import csv
import sqlite3
import sys
from pathlib import Path

_BATCH_SIZE = 5000
_PROGRESS_EVERY = 50_000
_HUMAN_ASSEMBLIES = {"hg38", "grch38"}

_CREATE_SQL = """
CREATE TABLE off_targets (
  id INTEGER PRIMARY KEY,
  spacer TEXT NOT NULL,
  off_target_sequence TEXT NOT NULL,
  chrom TEXT,
  pos INTEGER,
  detection_technique TEXT,
  cell_type TEXT,
  target_gene TEXT,
  source_pmid TEXT,
  is_experimentally_validated INTEGER NOT NULL,
  identity TEXT,
  mismatches INTEGER,
  bulges INTEGER
);
"""

_INDEX_SQL = [
    "CREATE INDEX idx_spacer ON off_targets(spacer);",
    "CREATE INDEX idx_target_gene ON off_targets(target_gene);",
    "CREATE INDEX idx_cell_type ON off_targets(cell_type);",
]

_INSERT_SQL = """
INSERT INTO off_targets
  (spacer, off_target_sequence, chrom, pos, detection_technique,
   cell_type, target_gene, source_pmid, is_experimentally_validated,
   identity, mismatches, bulges)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def _clean(value: str | None) -> str | None:
    """Strip whitespace; map empty / 'NULL' / 'NA' / '.' to None."""
    if value is None:
        return None
    stripped = value.strip()
    if not stripped or stripped.upper() in {"NULL", "NA", "N/A", "."}:
        return None
    return stripped


def _to_int(value: str | None) -> int | None:
    cleaned = _clean(value)
    if cleaned is None:
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


def _to_bool_int(value: str | None) -> int:
    cleaned = _clean(value)
    if cleaned is None:
        return 0
    return 1 if cleaned.lower() in {"1", "true", "yes", "y", "t"} else 0


def _is_human(assembly: str | None) -> bool:
    cleaned = _clean(assembly)
    if cleaned is None:
        return False
    return cleaned.lower() in _HUMAN_ASSEMBLIES


def _row_to_tuple(row: dict[str, str]) -> tuple | None:
    spacer = _clean(row.get("Protospacer_sequence"))
    if spacer is None:
        return None

    off_target = _clean(row.get("Sequence_show")) or _clean(row.get("Target_sequence"))
    if off_target is None:
        # No usable off-target sequence: skip rather than insert a NULL.
        return None

    chrom = _clean(row.get("chr"))
    pos = _to_int(row.get("start"))
    detection_technique = _clean(row.get("Technology"))
    cell_type = _clean(row.get("Source"))
    target_gene = _clean(row.get("Gene_symbol")) or _clean(row.get("Gene_OR_Locus"))
    source_pmid = _clean(row.get("PMID"))
    is_validated = _to_bool_int(row.get("Validation"))
    identity = _clean(row.get("Identity"))
    mismatches = _to_int(row.get("Mismach"))  # source typo preserved
    bulges = _to_int(row.get("Bulge"))

    return (
        spacer,
        off_target,
        chrom,
        pos,
        detection_technique,
        cell_type,
        target_gene,
        source_pmid,
        is_validated,
        identity,
        mismatches,
        bulges,
    )


def _initialize_schema(conn: sqlite3.Connection) -> None:
    conn.execute("DROP TABLE IF EXISTS off_targets;")
    conn.execute(_CREATE_SQL)
    for stmt in _INDEX_SQL:
        conn.execute(stmt)
    conn.commit()


def load(input_path: Path, output_path: Path) -> int:
    """Load the upstream TSV into a fresh sqlite at ``output_path``.

    Returns the number of rows inserted.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        # Speed: large WAL + relaxed sync; safe because we rebuild from
        # the raw TSV on every run.
        conn.execute("PRAGMA journal_mode = MEMORY;")
        conn.execute("PRAGMA synchronous = OFF;")
        conn.execute("PRAGMA temp_store = MEMORY;")
        _initialize_schema(conn)

        with input_path.open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh, delimiter="\t")
            if reader.fieldnames is None:
                sys.stderr.write("input has no header row\n")
                return 0

            inserted = 0
            seen = 0
            skipped_nonhuman = 0
            skipped_empty = 0
            batch: list[tuple] = []

            for row in reader:
                seen += 1
                if not _is_human(row.get("Assembly")):
                    skipped_nonhuman += 1
                    if seen % _PROGRESS_EVERY == 0:
                        sys.stdout.write(
                            f"  seen={seen:,} inserted={inserted:,} "
                            f"nonhuman={skipped_nonhuman:,} empty={skipped_empty:,}\n"
                        )
                        sys.stdout.flush()
                    continue

                tup = _row_to_tuple(row)
                if tup is None:
                    skipped_empty += 1
                    if seen % _PROGRESS_EVERY == 0:
                        sys.stdout.write(
                            f"  seen={seen:,} inserted={inserted:,} "
                            f"nonhuman={skipped_nonhuman:,} empty={skipped_empty:,}\n"
                        )
                        sys.stdout.flush()
                    continue

                batch.append(tup)
                if len(batch) >= _BATCH_SIZE:
                    conn.executemany(_INSERT_SQL, batch)
                    inserted += len(batch)
                    batch.clear()

                if seen % _PROGRESS_EVERY == 0:
                    sys.stdout.write(
                        f"  seen={seen:,} inserted={inserted:,} "
                        f"nonhuman={skipped_nonhuman:,} empty={skipped_empty:,}\n"
                    )
                    sys.stdout.flush()

            if batch:
                conn.executemany(_INSERT_SQL, batch)
                inserted += len(batch)
                batch.clear()

        conn.commit()
        sys.stdout.write(
            f"done: seen={seen:,} inserted={inserted:,} "
            f"skipped_nonhuman={skipped_nonhuman:,} skipped_empty={skipped_empty:,}\n"
        )
        sys.stdout.flush()
        return inserted
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - operator tool
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)

    if not args.input.exists():
        sys.stderr.write(f"input file missing: {args.input}\n")
        return 2

    load(args.input, args.output)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
