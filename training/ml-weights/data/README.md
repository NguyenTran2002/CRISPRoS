# Bundled training data — provenance + licensing

This directory ships the upstream training datasets as committed repo
content so any clone can retrain end-to-end without re-fetching from
upstream GitHub (and so anyone reading the repo doesn't have to "go
scouting" for the data). Full legal posture is in repo `NOTICE` and
in `services/tools-ml/vendor/<tool>/SOURCE_COMMIT`.

## crispr_m/CIRCLE_seq_data.csv

- Source: https://github.com/lyotvincent/CRISPR-M
  (`datasets/CIRCLE(mismatch&insertion&deletion)/CIRCLE_seq_data.zip`,
  extracted)
- Pinned upstream commit: `6ade4696e287c155deaf549c1d3ad9f9476519e5` (2024-01-22)
- License: **MIT** (LICENSE file at upstream repo root). Redistribution
  with attribution is explicitly permitted.
- Schema: `sgRNA_seq, off_seq, Read, sgRNA_type, Cell, Read_normalised, label`
- Rows: ~584K (~7K positive off-targets across 10 sgRNAs)
- Used by: `scripts/train_crispr_m.py` (10-fold LOGOCV by `sgRNA_type`)

## deepmens/Wt.csv

- Source: https://github.com/Dingshumei/DeepMEns
  (`DeepMEns/WT_dataset/Wt.csv`, fetched from `master` branch via raw URL)
- Pinned upstream commit: `aa08e075062233ce62a6344e2030b726e89b24de` (2024-10-12)
- **Upstream GitHub repo: NO LICENSE file present** (verified
  2026-05-24 via `gh api repos/Dingshumei/DeepMEns/license` → 404).
- Operative license: **CC BY 4.0**, via the paper that introduces this
  dataset and explicitly directs readers to the upstream GitHub repo
  in its Data Availability statement:
  > Ding S, Jia C, et al. "DeepMEns: an ensemble model for predicting
  > sgRNA on-target activity based on multiple features."
  > Brief Funct Genomics, 2025. **DOI: 10.1093/bfgp/elae043**
  Redistribution-with-attribution is asserted under the CC BY 4.0
  published article + its embedded data-availability statement. See
  repo `NOTICE` and
  `services/tools-ml/vendor/deepmens/SOURCE_COMMIT` for the full chain
  of reasoning (Feist v. Rural Telephone (1991) — thin copyright on
  experimental measurements — is the secondary backstop).
- Schema: `21mer, Wt_Efficiency, RNAflod`
- Rows: ~55K labeled 21-mer sgRNAs with WT SpCas9 efficiency in [0, 1]
- Used by: `scripts/train_deepmens.py` (5-fold CV ensemble)
- **Required attribution** when publishing CRISPRoS scorer outputs that
  used these weights: cite DOI `10.1093/bfgp/elae043`.

## What's NOT bundled (deliberate)

- HF1/esp DeepMEns datasets — WT alone gives enough volume; the operator
  can add HF1/esp training in a future revision by mirroring `train_deepmens.py`.
- CRISPR-M epigenetic_data / GUIDE_II / GUIDE_III / PKD / SITE / PDH /
  dataset_I-2 — CIRCLE alone is the largest single source and gives the
  10-fold LOGOCV split called out in the upstream paper.
- DNA shape features for DeepMEns (`DeepMEns/*/DNA_shape/`) — these aren't
  used by the CRISPRoS reimplementation (the architecture has no shape
  input channel — see PATCHES.md).
