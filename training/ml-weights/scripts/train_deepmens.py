"""Train the DeepMEns architecture (CRISPRoS-shape) on the WT dataset.

Default: 5-fold CV ensemble — fold state_dicts averaged into a single output
`artifacts/weights/deepmens_ensemble.pt`. With --smoke, runs a single fold ×
1 epoch on a 2048-row subsample.

The produced weights file is byte-compatible with
services/tools-ml/deepmens.py:_DeepMEnsArchitecture — flip IS_PLACEHOLDER=False
after dropping the file into vendor/deepmens/weights.pt.

Data: Wt.csv from Dingshumei/DeepMEns, bundled under data/deepmens/.
Columns used: 21mer, Wt_Efficiency. The CRISPRoS reimpl takes a 20-nt spacer;
we trim the final base of the 21mer (a PAM-proximal position the published
DeepMEns paper sometimes calls "position 21"). See PATCHES.md.

The task is regression on Wt_Efficiency in [0,1]; we train with
BCEWithLogitsLoss against the float target (Wt_Efficiency is a soft label of
sgRNA on-target activity — the upstream paper treats it as a regression target
but the CRISPRoS-side scorer returns sigmoid → probability, so BCE on the soft
label is the cleanest fit for the existing API contract).
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr
from sklearn.model_selection import KFold
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.device import describe, select_device  # noqa: E402
from src.deepmens.architecture import DeepMEns, SPACER_LENGTH, TOTAL_LENGTH, encode_inputs  # noqa: E402

DATA_PATH = ROOT / "data" / "deepmens" / "Wt.csv"
OUT_PATH = ROOT / "artifacts" / "weights" / "deepmens_ensemble.pt"
LOG_DIR = ROOT / "artifacts" / "logs"


def setup_logging(smoke: bool) -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    suffix = "smoke" if smoke else "full"
    log_path = LOG_DIR / f"deepmens_{suffix}_{ts}.log"
    handlers: list[logging.Handler] = [logging.FileHandler(log_path), logging.StreamHandler(sys.stdout)]
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
        force=True,
    )
    logger = logging.getLogger("deepmens_train")
    logger.info("log file: %s", log_path)
    return logger


def encode_batch(seqs: list[str]) -> torch.Tensor:
    """Encode 21-mers as 20-nt spacers (drop last base), zero-pad context. (N,4,50)."""
    tensors = [encode_inputs(s[:SPACER_LENGTH], target_context=None).squeeze(0) for s in seqs]
    return torch.stack(tensors, dim=0)


def load_dataset(logger: logging.Logger, smoke: bool) -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Training data missing: {DATA_PATH}\n"
            "Run scripts/fetch_data.py or copy data/ from the package distribution."
        )
    df = pd.read_csv(DATA_PATH)
    # Drop any rows with non-21mer (defensive — should be clean).
    df = df[df["21mer"].str.len() == 21].reset_index(drop=True)
    # Clip target to [0,1] in case of upstream outliers (Wt_Efficiency is in that range
    # but we sigmoid the model output, so out-of-range labels would break BCE).
    df["Wt_Efficiency"] = df["Wt_Efficiency"].clip(0.0, 1.0)
    logger.info("loaded WT rows=%d mean_eff=%.4f", len(df), float(df["Wt_Efficiency"].mean()))
    if smoke:
        df = df.sample(n=min(2048, len(df)), random_state=42).reset_index(drop=True)
        logger.info("smoke subsample rows=%d", len(df))
    return df


def train_fold(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    device: torch.device,
    epochs: int,
    batch_size: int,
    lr: float,
    logger: logging.Logger,
    fold_idx: int,
) -> tuple[OrderedDict, float]:
    x_train = encode_batch(train_df["21mer"].tolist())
    y_train = torch.tensor(train_df["Wt_Efficiency"].values, dtype=torch.float32).reshape(-1, 1)
    x_val = encode_batch(val_df["21mer"].tolist())
    y_val = torch.tensor(val_df["Wt_Efficiency"].values, dtype=torch.float32).reshape(-1, 1)

    train_loader = DataLoader(TensorDataset(x_train, y_train), batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(TensorDataset(x_val, y_val), batch_size=batch_size, shuffle=False)

    model = DeepMEns().to(device)
    loss_fn = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    best_spearman = -2.0
    best_state: OrderedDict | None = None
    for epoch in range(1, epochs + 1):
        model.train()
        running = 0.0
        for xb, yb in train_loader:
            xb, yb = xb.to(device), yb.to(device)
            optimizer.zero_grad()
            logits = model(xb)
            loss = loss_fn(logits, yb)
            loss.backward()
            optimizer.step()
            running += float(loss.item()) * xb.size(0)
        train_loss = running / len(y_train)

        model.eval()
        preds: list[float] = []
        with torch.no_grad():
            for xb, _ in val_loader:
                xb = xb.to(device)
                logits = model(xb)
                preds.extend(torch.sigmoid(logits).cpu().numpy().reshape(-1).tolist())
        y_true = y_val.numpy().reshape(-1)
        try:
            corr, _ = spearmanr(y_true, preds)
            corr = float(corr) if corr is not None and not np.isnan(corr) else -1.0
        except Exception:
            corr = -1.0
        logger.info(
            "fold=%d epoch=%d train_loss=%.4f val_spearman=%.4f", fold_idx, epoch, train_loss, corr
        )
        if corr > best_spearman:
            best_spearman = corr
            best_state = OrderedDict((k, v.detach().cpu().clone()) for k, v in model.state_dict().items())

    if best_state is None:
        best_state = OrderedDict((k, v.detach().cpu().clone()) for k, v in model.state_dict().items())
    return best_state, best_spearman


def average_state_dicts(states: list[OrderedDict]) -> OrderedDict:
    if not states:
        raise ValueError("no state_dicts to average")
    keys = states[0].keys()
    avg = OrderedDict()
    for k in keys:
        stacked = torch.stack([s[k].float() for s in states], dim=0)
        avg[k] = stacked.mean(dim=0).to(states[0][k].dtype)
    return avg


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="1 fold × 1 epoch on subsample")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--folds", type=int, default=5)
    args = parser.parse_args()

    logger = setup_logging(args.smoke)
    device = select_device()
    logger.info("device=%s torch=%s", describe(device), torch.__version__)

    df = load_dataset(logger, args.smoke)

    epochs = 1 if args.smoke else args.epochs
    n_folds = 1 if args.smoke else max(2, args.folds)
    kf = KFold(n_splits=n_folds if not args.smoke else 5, shuffle=True, random_state=42)

    fold_states: list[OrderedDict] = []
    t0 = time.time()
    for fold_idx, (train_idx, val_idx) in enumerate(kf.split(df)):
        if args.smoke and fold_idx >= 1:
            break
        train_df = df.iloc[train_idx].reset_index(drop=True)
        val_df = df.iloc[val_idx].reset_index(drop=True)
        logger.info("fold=%d train_n=%d val_n=%d", fold_idx, len(train_df), len(val_df))
        state, corr = train_fold(
            train_df=train_df,
            val_df=val_df,
            device=device,
            epochs=epochs,
            batch_size=args.batch_size,
            lr=args.lr,
            logger=logger,
            fold_idx=fold_idx,
        )
        logger.info("fold=%d best_val_spearman=%.4f", fold_idx, corr)
        fold_states.append(state)

    avg_state = average_state_dicts(fold_states)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    torch.save(avg_state, OUT_PATH)
    wall = time.time() - t0
    logger.info(
        "wrote %s folds=%d wall=%.1fs total_length=%d",
        OUT_PATH,
        len(fold_states),
        wall,
        TOTAL_LENGTH,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
