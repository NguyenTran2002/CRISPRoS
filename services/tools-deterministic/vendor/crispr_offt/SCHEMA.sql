-- CRISPRoffT local sqlite schema (per docs/resources-v1.2.md §6 #11).
--
-- This schema is the v1 normalized projection of the bulk CRISPRoffT
-- dump from ccsm.uth.edu/CRISPRoffT/. The raw dump is multi-species and
-- multi-assembly; the canonical loader at vendor/crispr_offt/load.py
-- filters to human (Assembly IN ('hg38','GRCh38'), case-insensitive)
-- at load time and rebuilds the schema on each run (DROP TABLE IF EXISTS).
--
-- Loader is self-contained — running `sqlite3 <out> < SCHEMA.sql`
-- ahead of time is no longer required; this file is documentation.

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
  is_experimentally_validated INTEGER NOT NULL,  -- 0 or 1
  identity TEXT,                                  -- 'ON' or 'OFF' (CRISPRoffT classification)
  mismatches INTEGER,                             -- number of mismatches spacer vs off_target_sequence
  bulges INTEGER                                  -- number of DNA/RNA bulges
);
CREATE INDEX idx_spacer ON off_targets(spacer);
CREATE INDEX idx_target_gene ON off_targets(target_gene);
CREATE INDEX idx_cell_type ON off_targets(cell_type);
