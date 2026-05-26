# CRISPRoS ML training package (RTX 5090 / Blackwell)

Produces real trained weights for two CRISPRoS heavy ML scorers (currently
shipped as deterministic untrained placeholders) by training the PyTorch
reimplementations vendored in `services/tools-ml/` on RTX 5090.

| Scorer    | Topology                                  | Data                                  | Output                                |
|-----------|-------------------------------------------|---------------------------------------|---------------------------------------|
| CRISPR-M  | Conv1d-Conv1d-BiLSTM-Linear, in=(8, 24)   | CIRCLE (lyotvincent/CRISPR-M, MIT)    | `artifacts/weights/crispr_m_ensemble.pt`  |
| DeepMEns  | Conv1d-Conv1d-BiLSTM-Linear, in=(4, 50)   | WT (Dingshumei/DeepMEns, CC BY 4.0)   | `artifacts/weights/deepmens_ensemble.pt`  |

**Architectural divergence from upstream:** see `PATCHES.md`. TL;DR — the
training scripts target the CRISPRoS-shape PyTorch reimplementations
directly, not the upstream TensorFlow models. This sidesteps the
Blackwell + old-TF compat problem entirely. The produced weights are
biologically faithful to the **CRISPRoS topology** trained on the
**published data** — not to the upstream paper's exact reported numbers.

## Operator workflow

This package is committed in-repo at `training/ml-weights/`. The
trained weights also ship in-repo at
`services/tools-ml/vendor/{crispr_m,deepmens}/weights.pt`. Retraining
is only needed when (a) the upstream training data is refreshed, (b)
the architecture in `src/` changes, or (c) you want to regenerate
weights from scratch.

When you DO need to retrain, the workflow is: **port the
`training/ml-weights/` folder to the Windows RTX 5090 box → train there
→ port the whole folder back to the Mac (overwriting) → copy the two
new `.pt` files into the CRISPRoS repo's vendor dirs → commit.** No
"transmit" step crosses machines.

### 1. Port the folder to Windows

Copy the entire `training/ml-weights/` folder to the Windows box via
OneDrive, USB, or whatever transport you prefer. The folder is
self-contained: training data is bundled under `data/`, no internet
needed on the Windows side past `setup.bat`.

### 2. Setup (one-time, ~5-15 min) — on Windows

Prereqs: Windows 10/11 with NVIDIA driver supporting CUDA 12.8+,
[`uv`](https://docs.astral.sh/uv/) on PATH.

```bat
setup.bat
```

Installs Python 3.12, creates `.venv`, installs PyTorch nightly cu128
(required for Blackwell sm_120 — stable PyTorch <2.6 lacks it), and
verifies `torch.cuda.is_available()`.

### 3. Smoke test (~2 min) — on Windows

```bat
smoke_test.bat
```

Runs both training scripts with `--smoke` (1 fold × 1 epoch on a small
subsample of each dataset) and then `validate_weights.py` to confirm the
produced state_dicts match the CRISPRoS-side `_CrisprMArchitecture` and
`_DeepMEnsArchitecture` shapes exactly. If smoke passes, the full run will
work.

### 4. Full training (~25 min on RTX 5090) — on Windows

```bat
run_all.bat
```

- CRISPR-M: 10-fold LOGOCV by sgRNA (CIRCLE), 20 epochs/fold, batch 512.
  Fold state_dicts averaged into a single ensemble checkpoint.
  Empirical wall on RTX 5090: ~22 min.
- DeepMEns: 5-fold CV (WT), 30 epochs/fold, batch 256. Fold state_dicts
  averaged. Empirical wall on RTX 5090: ~2 min.
- `validate_weights.py` re-runs at the end (strict shape check).
- `sanity_check.py --skip-public-api` re-runs at the end (does the model
  produce learned signal? AUROC > 0.7 + Spearman > 0.4 on a held-out
  100-row sample of bundled training data).

Per-tool training is also available standalone:

```bat
train_crispr_m.bat
train_deepmens.bat
```

Pass `--epochs N`, `--batch-size N`, `--folds N`, `--lr X` to override defaults.

### 5. Port the folder back

After `run_all.bat` finishes, port the whole `training/ml-weights/`
folder back to your dev machine, overwriting the local copy. Everything
outside `artifacts/` is byte-identical between the two machines (no
code edits happen on Windows), so the overwrite is safe. What actually changes:

- `artifacts/weights/crispr_m_ensemble.pt`  — the real trained weights
- `artifacts/weights/deepmens_ensemble.pt`  — the real trained weights
- `artifacts/logs/*.log`                     — per-fold training logs (audit trail)

### 6. Drop the weights into CRISPRoS — on the dev machine

```bash
cp training/ml-weights/artifacts/weights/crispr_m_ensemble.pt \
   services/tools-ml/vendor/crispr_m/weights.pt
cp training/ml-weights/artifacts/weights/deepmens_ensemble.pt \
   services/tools-ml/vendor/deepmens/weights.pt
```

(Optional but recommended) — re-run the sanity check from inside the
CRISPRoS repo to exercise the production scorer modules end-to-end via
their public API (`score_off_target` + `score_on_target`), not just the
package's own architecture clones. This catches encoder mismatches and
API contract issues that the package-side test cannot see:

```bash
cd training/ml-weights
.venv/bin/python scripts/sanity_check.py
```

The `--skip-public-api` flag is implied during `run_all.bat` (Windows
doesn't have the CRISPRoS repo). Without that flag, when run from
inside the CRISPRoS repo, the script auto-detects the production
modules and runs both (A) the package-side test AND (B) the public-API
test. Skips (B) gracefully if either the repo isn't reachable or the
vendor weights weren't populated.

Then flip `IS_PLACEHOLDER = True` → `IS_PLACEHOLDER = False` in:

- `services/tools-ml/crispr_m.py` (line ~65)
- `services/tools-ml/deepmens.py` (line ~57)

Then commit. Suggested message:

> `ml(weights): vendor real trained CRISPR-M + DeepMEns weights from RTX 5090 training package`

## Outputs

```
artifacts/
├── weights/
│   ├── crispr_m_ensemble.pt    # CRISPRoS-shape state_dict, fold-averaged
│   └── deepmens_ensemble.pt    # CRISPRoS-shape state_dict, fold-averaged
└── logs/
    ├── crispr_m_full_<timestamp>.log
    └── deepmens_full_<timestamp>.log
```

The log files record per-fold per-epoch train_loss + val metric (AUROC
for CRISPR-M, Spearman for DeepMEns). These are the auditable signal that
training converged.

## Compatibility / risk notes

- **PyTorch nightly cu128.** Stable PyTorch <2.6 does NOT have Blackwell
  (sm_120) kernels. The package pins `--extra-index-url
  https://download.pytorch.org/whl/nightly/cu128`. If nightly is unstable
  on training day, fall back to PyTorch ≥2.6 stable when it ships with
  Blackwell support and update `requirements.txt`.
- **CPU fallback** if the GPU path breaks: the scripts call
  `select_device()` which prefers CUDA > MPS > CPU. Setting
  `CUDA_VISIBLE_DEVICES=""` in the environment forces CPU. CPU training
  takes ~10× longer but is otherwise functionally identical.
- **Empirical convergence** (RTX 5090, full run): CRISPR-M holdout-fold
  val_auroc reached ~0.97 by epoch 20 across all 10 folds. DeepMEns
  holdout-fold val_spearman reached ~0.84 by epoch 30 across all 5 folds.
- **Architectural patches:** see `PATCHES.md` for the divergences from the
  upstream TF models (framework choice, CRISPR-M simplified to
  single-branch, DeepMEns input extended to 50 cols with zero-padded
  context channels).

## Files

```
training/ml-weights/
├── README.md
├── PATCHES.md
├── requirements.txt
├── setup.bat
├── smoke_test.bat
├── run_all.bat
├── train_crispr_m.bat
├── train_deepmens.bat
├── sanity_check.bat
├── scripts/
│   ├── train_crispr_m.py
│   ├── train_deepmens.py
│   ├── validate_weights.py
│   └── sanity_check.py
├── src/
│   ├── crispr_m/architecture.py      # CRISPRoS-shape PyTorch CrisprM
│   ├── deepmens/architecture.py      # CRISPRoS-shape PyTorch DeepMEns
│   └── common/device.py
├── data/
│   ├── README.md                     # provenance
│   ├── crispr_m/CIRCLE_seq_data.csv  # ~49 MB
│   └── deepmens/Wt.csv               # ~3 MB
└── artifacts/                         # written at run time
    ├── weights/
    └── logs/
```

## Licenses (training data)

- CRISPR-M / CIRCLE: MIT (lyotvincent/CRISPR-M)
- DeepMEns / WT: CC BY 4.0 (Dingshumei/DeepMEns; cite Wang 2023)

The produced weights are derivative works of these datasets. Operator
attribution responsibility lives with the CRISPRoS NOTICE file.
