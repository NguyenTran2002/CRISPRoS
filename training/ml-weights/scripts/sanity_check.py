"""Post-train sanity check — does the trained model produce learned signal?

Runs AFTER `run_all.bat` (or `train_*.py`) has produced the two weight files
under `artifacts/weights/`. Two layers of test:

(A) **Package-side test** (always runs): loads weights into the package's
    own CRISPRoS-shape architectures, samples real labeled rows from the
    bundled training data, checks AUROC (CRISPR-M) and Spearman (DeepMEns)
    on a held-out 100-row sample. Validates the model actually learned
    signal, not just "ran to completion".

(B) **CRISPRoS-public-API test** (only when run from inside the CRISPRoS
    repo with the trained weights dropped into vendor/): imports the
    production scorer modules at `services/tools-ml/{crispr_m,deepmens}.py`
    and calls `score_off_target` / `score_on_target` directly. Validates
    the production inference path end-to-end — catches encoder mismatches
    (e.g., production's narrower base alphabet vs the package training
    encoder), API contract issues, etc.

Run after training:

    .venv\\Scripts\\python.exe scripts\\sanity_check.py     # Windows
    .venv/bin/python scripts/sanity_check.py               # Mac/Linux

Or use the wrapper:

    sanity_check.bat                                        # Windows

Verdict thresholds:
  CRISPR-M:  AUROC > 0.7   on 100-row mixed sample (training reaches ~0.97 fold-internal)
  DeepMEns:  Spearman > 0.4 on 100-row mixed sample (training reaches ~0.84 fold-internal)

The held-out 100-row mixed sample is much easier than the fold-internal
holdout metric (it shares sgRNA distribution with training). Numbers
below those thresholds suggest the model didn't learn — investigate
training logs at `artifacts/logs/`.

Calibration note: the trained probabilities are compressed around 0.45-0.51
(absolute separation 0.003-0.005 between pos/neg means) due to the
pos_weight rebalancing during training. The ranking metric is what matters,
not absolute probability magnitudes. Downstream consumers should threshold
on ranks/quantiles, not raw probability values.

CIRCLE underscore note: the training encoder accepts '_' (CIRCLE indel
marker) as zero-column; the CRISPRoS production encoder only accepts '-'
and 'N'. The (B) test normalizes '_' -> '-' before calling the public API,
matching what real production callers do (CRISPRitz emits '-' for indels,
not '_').
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from collections import OrderedDict
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.crispr_m.architecture import CrisprM, encode_pair  # noqa: E402
from src.deepmens.architecture import DeepMEns, SPACER_LENGTH, encode_inputs  # noqa: E402

CIRCLE_PATH = ROOT / "data" / "crispr_m" / "CIRCLE_seq_data.csv"
WT_PATH = ROOT / "data" / "deepmens" / "Wt.csv"
CRISPR_M_WEIGHTS = ROOT / "artifacts" / "weights" / "crispr_m_ensemble.pt"
DEEPMENS_WEIGHTS = ROOT / "artifacts" / "weights" / "deepmens_ensemble.pt"

CRISPRM_AUROC_THRESHOLD = 0.7
DEEPMENS_SPEARMAN_THRESHOLD = 0.4


# ─────────────── (A) Package-side test ───────────────

def _clean_seq(seq: str) -> str:
    """CIRCLE uses '_' for indels; both '_' and '-' decode to zero-columns
    in the package training encoder."""
    return seq.upper().replace("_", "-")


def test_crispr_m_package() -> tuple[bool, dict]:
    if not CRISPR_M_WEIGHTS.exists():
        return False, {"error": f"weights file missing: {CRISPR_M_WEIGHTS}"}

    print(f"Loading CRISPR-M weights from {CRISPR_M_WEIGHTS.name}...")
    model = CrisprM()
    state = torch.load(CRISPR_M_WEIGHTS, map_location="cpu", weights_only=True)
    model.load_state_dict(state, strict=True)
    model.eval()

    print(f"Loading CIRCLE from {CIRCLE_PATH.name}...")
    circle = pd.read_csv(CIRCLE_PATH)
    pos_rows = circle[circle["label"] > 0].sample(n=50, random_state=0)
    neg_rows = circle[circle["label"] == 0].sample(n=50, random_state=0)

    def score(spacer: str, off: str) -> float:
        x = encode_pair(_clean_seq(spacer), _clean_seq(off))
        with torch.no_grad():
            logit = model(x)
        return float(torch.sigmoid(logit).item())

    pos_scores = np.array([score(r["sgRNA_seq"], r["off_seq"]) for _, r in pos_rows.iterrows()])
    neg_scores = np.array([score(r["sgRNA_seq"], r["off_seq"]) for _, r in neg_rows.iterrows()])

    y_true = np.concatenate([np.ones(50), np.zeros(50)])
    y_pred = np.concatenate([pos_scores, neg_scores])
    auc = roc_auc_score(y_true, y_pred)

    metrics = {
        "pos_mean": float(pos_scores.mean()),
        "pos_median": float(np.median(pos_scores)),
        "neg_mean": float(neg_scores.mean()),
        "neg_median": float(np.median(neg_scores)),
        "separation": float(pos_scores.mean() - neg_scores.mean()),
        "auroc": float(auc),
    }
    passed = auc > CRISPRM_AUROC_THRESHOLD
    return passed, metrics


def test_deepmens_package() -> tuple[bool, dict]:
    if not DEEPMENS_WEIGHTS.exists():
        return False, {"error": f"weights file missing: {DEEPMENS_WEIGHTS}"}

    print(f"Loading DeepMEns weights from {DEEPMENS_WEIGHTS.name}...")
    model = DeepMEns()
    state = torch.load(DEEPMENS_WEIGHTS, map_location="cpu", weights_only=True)
    model.load_state_dict(state, strict=True)
    model.eval()

    print(f"Loading WT from {WT_PATH.name}...")
    wt = pd.read_csv(WT_PATH)
    wt = wt[wt["21mer"].str.len() == 21].reset_index(drop=True)
    hi_thr = wt["Wt_Efficiency"].quantile(0.75)
    lo_thr = wt["Wt_Efficiency"].quantile(0.25)
    hi = wt[wt["Wt_Efficiency"] >= hi_thr].sample(n=50, random_state=0)
    lo = wt[wt["Wt_Efficiency"] <= lo_thr].sample(n=50, random_state=0)

    def score(spacer21: str) -> float:
        # Match training: first 20 nt of the 21mer; context is zero.
        x = encode_inputs(spacer21[:SPACER_LENGTH], target_context=None)
        with torch.no_grad():
            logit = model(x)
        return float(torch.sigmoid(logit).item())

    hi_scores = np.array([score(s) for s in hi["21mer"].tolist()])
    lo_scores = np.array([score(s) for s in lo["21mer"].tolist()])
    all_scores = np.concatenate([hi_scores, lo_scores])
    all_truth = np.concatenate([hi["Wt_Efficiency"].values, lo["Wt_Efficiency"].values])
    corr, p = spearmanr(all_truth, all_scores)

    metrics = {
        "hi_mean": float(hi_scores.mean()),
        "hi_median": float(np.median(hi_scores)),
        "lo_mean": float(lo_scores.mean()),
        "lo_median": float(np.median(lo_scores)),
        "separation": float(hi_scores.mean() - lo_scores.mean()),
        "spearman": float(corr) if corr is not None else float("nan"),
        "spearman_p": float(p) if p is not None else float("nan"),
        "hi_threshold": float(hi_thr),
        "lo_threshold": float(lo_thr),
    }
    passed = corr is not None and corr > DEEPMENS_SPEARMAN_THRESHOLD
    return passed, metrics


# ─────────────── (B) CRISPRoS-public-API test (optional, Mac-only) ───────────────

def _try_load_crispros_modules():
    """Return (cm_module, dm_module) if the CRISPRoS repo is reachable AND
    the vendor weights are populated with the trained checkpoint. Otherwise
    (None, None, reason)."""
    # In-repo layout: this package lives at CRISPRoS-root/training/ml-weights/,
    # so services/tools-ml/ is two levels up. Fall back to ROOT.parent for the
    # legacy sibling-folder layout (CRISPRoS-root/crispros-ml-training-package/).
    candidate = ROOT.parent.parent / "services" / "tools-ml"
    if not candidate.exists():
        candidate = ROOT.parent / "services" / "tools-ml"
    if not candidate.exists():
        return None, None, f"CRISPRoS services/tools-ml not found at {candidate}"
    cm_path = candidate / "crispr_m.py"
    dm_path = candidate / "deepmens.py"
    if not (cm_path.exists() and dm_path.exists()):
        return None, None, "scorer module files missing from services/tools-ml/"
    cm_vendor = candidate / "vendor" / "crispr_m" / "weights.pt"
    dm_vendor = candidate / "vendor" / "deepmens" / "weights.pt"
    if not (cm_vendor.exists() and dm_vendor.exists()):
        return None, None, (
            f"vendor weights not populated; expected\n  {cm_vendor}\n  {dm_vendor}\n"
            f"Copy artifacts/weights/*.pt into those paths before running the public-API test."
        )

    def _load(name: str, path: Path):
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    try:
        import structlog  # noqa: F401 — required by the scorer modules
    except ImportError:
        return None, None, "structlog not installed in this venv (pip install structlog)"

    try:
        cm_mod = _load("crispros_cm_test", cm_path)
        dm_mod = _load("crispros_dm_test", dm_path)
    except Exception as exc:
        return None, None, f"failed to import scorer modules: {exc!r}"
    return cm_mod, dm_mod, None


def test_crispros_public_api() -> tuple[bool | None, dict]:
    """Optional Mac-side test using the CRISPRoS production scorers directly.
    Returns (None, {...}) when skipped (not reachable), (True, {...}) when
    passed, (False, {...}) when failed."""
    cm_mod, dm_mod, reason = _try_load_crispros_modules()
    if cm_mod is None:
        return None, {"skipped": reason}

    # CRISPR-M: rerun the same 50/50 sample through the public API.
    circle = pd.read_csv(CIRCLE_PATH)
    pos_rows = circle[circle["label"] > 0].sample(n=50, random_state=0)
    neg_rows = circle[circle["label"] == 0].sample(n=50, random_state=0)
    pos = np.array([
        cm_mod.score_off_target(_clean_seq(r["sgRNA_seq"]), _clean_seq(r["off_seq"]))
        for _, r in pos_rows.iterrows()
    ])
    neg = np.array([
        cm_mod.score_off_target(_clean_seq(r["sgRNA_seq"]), _clean_seq(r["off_seq"]))
        for _, r in neg_rows.iterrows()
    ])
    cm_auc = float(roc_auc_score(np.concatenate([np.ones(50), np.zeros(50)]), np.concatenate([pos, neg])))

    # DeepMEns: rerun the same hi/lo sample. score_on_target requires a
    # 30-nt context — pass 'A'*30 to match training distribution closely
    # (training fed all-zero context channels; encoder zeros 'A' less than
    # the no-input path but it's the simplest comparable input).
    wt = pd.read_csv(WT_PATH)
    wt = wt[wt["21mer"].str.len() == 21].reset_index(drop=True)
    hi = wt[wt["Wt_Efficiency"] >= wt["Wt_Efficiency"].quantile(0.75)].sample(n=50, random_state=0)
    lo = wt[wt["Wt_Efficiency"] <= wt["Wt_Efficiency"].quantile(0.25)].sample(n=50, random_state=0)
    hi_s = np.array([dm_mod.score_on_target(s[:20], "A" * 30) for s in hi["21mer"].tolist()])
    lo_s = np.array([dm_mod.score_on_target(s[:20], "A" * 30) for s in lo["21mer"].tolist()])
    all_truth = np.concatenate([hi["Wt_Efficiency"].values, lo["Wt_Efficiency"].values])
    all_scores = np.concatenate([hi_s, lo_s])
    dm_corr_obj, _ = spearmanr(all_truth, all_scores)
    dm_corr = float(dm_corr_obj) if dm_corr_obj is not None else float("nan")

    metrics = {
        "crispr_m_auroc_via_public_api": cm_auc,
        "deepmens_spearman_via_public_api": dm_corr,
    }
    passed = cm_auc > CRISPRM_AUROC_THRESHOLD and dm_corr > DEEPMENS_SPEARMAN_THRESHOLD
    return passed, metrics


# ─────────────── main ───────────────

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--skip-public-api",
        action="store_true",
        help="Skip the optional CRISPRoS public-API test even if reachable.",
    )
    args = parser.parse_args()

    issues: list[str] = []

    print("=" * 70)
    print("(A) Package-side CRISPR-M test")
    print("=" * 70)
    cm_pass, cm_metrics = test_crispr_m_package()
    if "error" in cm_metrics:
        print(f"  ERROR: {cm_metrics['error']}")
        issues.append(f"crispr_m: {cm_metrics['error']}")
    else:
        print(f"  positives mean={cm_metrics['pos_mean']:.4f}  median={cm_metrics['pos_median']:.4f}")
        print(f"  negatives mean={cm_metrics['neg_mean']:.4f}  median={cm_metrics['neg_median']:.4f}")
        print(f"  separation:    {cm_metrics['separation']:+.4f}")
        print(f"  AUROC:         {cm_metrics['auroc']:.4f}")
        print(f"  VERDICT: {'PASS' if cm_pass else 'FAIL'} (need AUROC > {CRISPRM_AUROC_THRESHOLD})")
        if not cm_pass:
            issues.append(f"crispr_m AUROC {cm_metrics['auroc']:.4f} <= {CRISPRM_AUROC_THRESHOLD}")

    print()
    print("=" * 70)
    print("(A) Package-side DeepMEns test")
    print("=" * 70)
    dm_pass, dm_metrics = test_deepmens_package()
    if "error" in dm_metrics:
        print(f"  ERROR: {dm_metrics['error']}")
        issues.append(f"deepmens: {dm_metrics['error']}")
    else:
        print(f"  hi-quartile (Wt_Efficiency >= {dm_metrics['hi_threshold']:.4f}): mean={dm_metrics['hi_mean']:.4f}")
        print(f"  lo-quartile (Wt_Efficiency <= {dm_metrics['lo_threshold']:.4f}): mean={dm_metrics['lo_mean']:.4f}")
        print(f"  separation: {dm_metrics['separation']:+.4f}")
        print(f"  Spearman:   {dm_metrics['spearman']:.4f} (p={dm_metrics['spearman_p']:.2e})")
        print(f"  VERDICT: {'PASS' if dm_pass else 'FAIL'} (need Spearman > {DEEPMENS_SPEARMAN_THRESHOLD})")
        if not dm_pass:
            issues.append(f"deepmens Spearman {dm_metrics['spearman']:.4f} <= {DEEPMENS_SPEARMAN_THRESHOLD}")

    print()
    print("=" * 70)
    print("(B) CRISPRoS public-API test (optional)")
    print("=" * 70)
    if args.skip_public_api:
        print("  SKIPPED via --skip-public-api")
    else:
        api_pass, api_metrics = test_crispros_public_api()
        if api_pass is None:
            print(f"  SKIPPED: {api_metrics['skipped']}")
        else:
            print(f"  CRISPR-M via public API:  AUROC    = {api_metrics['crispr_m_auroc_via_public_api']:.4f}")
            print(f"  DeepMEns via public API:  Spearman = {api_metrics['deepmens_spearman_via_public_api']:.4f}")
            print(f"  VERDICT: {'PASS' if api_pass else 'FAIL'}")
            if not api_pass:
                issues.append("public-API metrics below threshold")

    print()
    print("=" * 70)
    if issues:
        print("OVERALL: FAIL")
        for i in issues:
            print(f"  - {i}")
        return 1
    print("OVERALL: PASS — weights produce learned signal, inference path works.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
