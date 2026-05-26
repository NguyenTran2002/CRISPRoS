"""Train the CRISPR-M architecture (CRISPRoS-shape) on the CIRCLE dataset.

Default: 10-fold LOGOCV by sgRNA, ensemble averaging of fold state_dicts into a
single output `artifacts/weights/crispr_m_ensemble.pt`. With --smoke, runs a
single fold × 1 epoch on a 4096-row subsample to validate the code path
(~30-60 s on CPU; <10 s on RTX 5090).

The produced weights file is byte-compatible with
services/tools-ml/crispr_m.py:_CrisprMArchitecture — flip IS_PLACEHOLDER=False
after dropping the file into vendor/crispr_m/weights.pt.

Data: CIRCLE_seq_data.csv from lyotvincent/CRISPR-M, bundled under
data/crispr_m/. Columns used: sgRNA_seq, off_seq, sgRNA_type, label.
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
from sklearn.metrics import roc_auc_score
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.device import describe, select_device  # noqa: E402
from src.crispr_m.architecture import ALIGNED_LENGTH, CrisprM, encode_pair  # noqa: E402

DATA_PATH = ROOT / "data" / "crispr_m" / "CIRCLE_seq_data.csv"
OUT_PATH = ROOT / "artifacts" / "weights" / "crispr_m_ensemble.pt"
LOG_DIR = ROOT / "artifacts" / "logs"

# CIRCLE has 10 sgRNAs — LOGOCV holds out one at a time.
SGRNA_TYPES = [
    "GAACACAAAGCATAGACTGCNGG",
    "GGGAAAGACCCAGCATCCGTNGG",
    "GGCACTGCGGCTGGAGGTGGNGG",
    "GGAATCCCTTCTGCAGCACCNGG",
    "GAGTCCGAGCAGAAGAAGAANGG",
    "GTTGCCCCACAGGGCAGTAANGG",
    "GACCCCCTCCACCCCGCCTCNGG",
    "GGCCCAGACTGAGCACGTGANGG",
    "GGGTGGGGGGAGTTTGCTCCNGG",
    "GGTGAGTGAGTGTGTGCGTGNGG",
]


def setup_logging(smoke: bool) -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    suffix = "smoke" if smoke else "full"
    log_path = LOG_DIR / f"crispr_m_{suffix}_{ts}.log"
    handlers: list[logging.Handler] = [logging.FileHandler(log_path), logging.StreamHandler(sys.stdout)]
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
        force=True,
    )
    logger = logging.getLogger("crispr_m_train")
    logger.info("log file: %s", log_path)
    return logger


def encode_batch(spacers: list[str], off_targets: list[str]) -> torch.Tensor:
    """Stack per-row encodings into (N, 8, 24)."""
    tensors = [encode_pair(s, o).squeeze(0) for s, o in zip(spacers, off_targets)]
    return torch.stack(tensors, dim=0)


def load_circle(logger: logging.Logger, smoke: bool) -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Training data missing: {DATA_PATH}\n"
            "Run scripts/fetch_data.py or copy data/ from the package distribution."
        )
    df = pd.read_csv(DATA_PATH)
    logger.info("loaded CIRCLE rows=%d positives=%d", len(df), int((df["label"] > 0).sum()))
    if smoke:
        # Stratified sample so the smoke test still has some positives.
        pos = df[df["label"] > 0].sample(n=min(256, int((df["label"] > 0).sum())), random_state=42)
        neg = df[df["label"] == 0].sample(n=4096 - len(pos), random_state=42)
        df = pd.concat([pos, neg]).sample(frac=1.0, random_state=42).reset_index(drop=True)
        logger.info("smoke subsample rows=%d positives=%d", len(df), int((df["label"] > 0).sum()))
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
    x_train = encode_batch(train_df["sgRNA_seq"].tolist(), train_df["off_seq"].tolist())
    y_train = torch.tensor(train_df["label"].values, dtype=torch.float32).reshape(-1, 1)
    x_val = encode_batch(val_df["sgRNA_seq"].tolist(), val_df["off_seq"].tolist())
    y_val = torch.tensor(val_df["label"].values, dtype=torch.float32).reshape(-1, 1)

    train_loader = DataLoader(TensorDataset(x_train, y_train), batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(TensorDataset(x_val, y_val), batch_size=batch_size, shuffle=False)

    model = CrisprM().to(device)
    # Class imbalance: pos_weight ~= n_neg / n_pos.
    n_pos = max(1, int(y_train.sum().item()))
    pos_weight = torch.tensor([(len(y_train) - n_pos) / n_pos], device=device)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    best_auc = 0.0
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
            auc = float(roc_auc_score(y_true, preds))
        except ValueError:
            auc = float("nan")
        logger.info("fold=%d epoch=%d train_loss=%.4f val_auroc=%.4f", fold_idx, epoch, train_loss, auc)
        if auc > best_auc:
            best_auc = auc
            best_state = OrderedDict((k, v.detach().cpu().clone()) for k, v in model.state_dict().items())

    if best_state is None:
        best_state = OrderedDict((k, v.detach().cpu().clone()) for k, v in model.state_dict().items())
    return best_state, best_auc


def average_state_dicts(states: list[OrderedDict]) -> OrderedDict:
    """Simple parameter-mean ensemble over fold state_dicts."""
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
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=512)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--folds", type=int, default=10, help="number of LOGOCV folds (≤10)")
    args = parser.parse_args()

    logger = setup_logging(args.smoke)
    device = select_device()
    logger.info("device=%s torch=%s", describe(device), torch.__version__)

    df = load_circle(logger, args.smoke)

    epochs = 1 if args.smoke else args.epochs
    n_folds = 1 if args.smoke else min(args.folds, 10)

    fold_states: list[OrderedDict] = []
    t0 = time.time()
    for fold_idx in range(n_folds):
        sgrna = SGRNA_TYPES[fold_idx]
        val_df = df[df["sgRNA_type"] == sgrna]
        train_df = df[df["sgRNA_type"] != sgrna]
        if args.smoke:
            # In smoke mode the subsample may not contain the holdout sgRNA;
            # do a 90/10 random split instead.
            split = int(len(df) * 0.9)
            train_df, val_df = df.iloc[:split], df.iloc[split:]
        logger.info(
            "fold=%d holdout=%s train_n=%d val_n=%d",
            fold_idx,
            sgrna,
            len(train_df),
            len(val_df),
        )
        if len(train_df) == 0 or len(val_df) == 0:
            logger.warning("fold=%d skipped (empty split)", fold_idx)
            continue
        state, auc = train_fold(
            train_df=train_df.reset_index(drop=True),
            val_df=val_df.reset_index(drop=True),
            device=device,
            epochs=epochs,
            batch_size=args.batch_size,
            lr=args.lr,
            logger=logger,
            fold_idx=fold_idx,
        )
        logger.info("fold=%d best_val_auroc=%.4f", fold_idx, auc)
        fold_states.append(state)

    avg_state = average_state_dicts(fold_states)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    torch.save(avg_state, OUT_PATH)
    wall = time.time() - t0
    logger.info(
        "wrote %s folds=%d wall=%.1fs aligned_length=%d",
        OUT_PATH,
        len(fold_states),
        wall,
        ALIGNED_LENGTH,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
