"""Local CPU DeepMEns independent on-target scorer.

Wraps a PyTorch reimplementation of the published DeepMEns (Wang 2023)
single-branch CNN+BiLSTM topology for sgRNA on-target activity prediction.
This is the *independent* scorer used to cross-validate the primary
on-target scorer (`score_on_target_primary`, Task D2.2 — Bioconductor
crisprScore). Disagreement between the two is flagged at the orchestrator
level (Phase 5), not here.

Weights load lazily on first call -- /healthz stays dependency-free per
CLAUDE.md. The DeepMEns model is small (~5 MB resident); first-call cost
is dominated by the torch import (~1-2 s on M1 Max).

Path B status (v1)
------------------
The upstream DeepMEns repository was NOT vendored into this codebase due
to provenance / Untrusted-Code-Integration concerns at Stage 2
author-time -- a fresh clone of an external repo to copy its code and
load its pickled weights is gated behind explicit operator approval.
See `services/tools-ml/vendor/deepmens/SOURCE_COMMIT` for the choice
rationale (DeepMEns vs CrnnCrispr) and the operator handoff procedure.

v1 ships:
  * A faithful PyTorch reimplementation of the published topology
    (`_DeepMEnsArchitecture` below) sized to take a one-hot encoded
    spacer tensor of shape (B, 4, 20) plus a 30-nt context window
    one-hot of shape (B, 4, 30), concatenated and fed through a
    CNN+BiLSTM stack, emitting a scalar per-spacer logit.
  * An UNTRAINED placeholder weight file at
    `services/tools-ml/vendor/deepmens/weights.pt`, materialized
    deterministically on first call (fixed RNG seed 1731).

The placeholder is identifiable: its state_dict is initialized from a
fixed seed and the module-level constant `IS_PLACEHOLDER` is True.
DO NOT INTERPRET THE SCORES FROM THIS BUILD AS BIOLOGICALLY MEANINGFUL.
Replace `weights.pt` with the upstream "best" checkpoint and flip
`IS_PLACEHOLDER = False` before any biological use.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final

import structlog

_logger = structlog.get_logger(__name__)

MODEL_ID: Final = "deepmens_v1"

SPACER_LENGTH: Final = 20
CONTEXT_LENGTH: Final = 30

_BASE_INDEX: Final[dict[str, int]] = {"A": 0, "C": 1, "G": 2, "T": 3}

# Real trained weights vendored 2026-05-24 from training/ml-weights/
# (RTX 5090 run, 5-fold CV on WT, per-fold val_spearman ~0.84).
IS_PLACEHOLDER: Final = False

# Fixed seed for deterministic placeholder weights (per Path-B spec).
_PLACEHOLDER_SEED: Final = 1731

_model: Any = None  # torch.nn.Module after lazy load


def get_deepmens_model() -> Any:
    """Lazy-load the DeepMEns model on the CPU device.

    Idempotent: the second call returns the cached `_model` without
    touching disk or re-importing torch.
    """
    global _model
    if _model is None:
        import torch

        weights_path = _resolve_weights_path()
        if IS_PLACEHOLDER and not weights_path.exists():
            _logger.info("deepmens_materializing_placeholder", path=str(weights_path))
            _materialize_placeholder_weights(weights_path)
        _logger.info(
            "deepmens_loading",
            path=str(weights_path),
            is_placeholder=IS_PLACEHOLDER,
        )
        module = _DeepMEnsArchitecture()
        state = torch.load(
            weights_path,
            map_location=torch.device("cpu"),
            weights_only=True,
        )
        module.load_state_dict(state)
        module.eval()
        module.to(torch.device("cpu"))
        _model = module
        _logger.info("deepmens_loaded", is_placeholder=IS_PLACEHOLDER)
    return _model


def reset_deepmens_cache() -> None:
    """Test helper: drop the cached model."""
    global _model
    _model = None


def _resolve_weights_path() -> Path:
    """Return the path to the bundled DeepMEns weights file."""
    return Path(__file__).resolve().parent / "vendor" / "deepmens" / "weights.pt"


def encode_inputs(spacer: str, target_context: str) -> Any:
    """Encode (spacer, target_context) into the DeepMEns input tensor.

    Returns a torch.Tensor of shape (1, 4, SPACER_LENGTH + CONTEXT_LENGTH)
    on the CPU device, float32. The spacer occupies the first SPACER_LENGTH
    columns and the context window the next CONTEXT_LENGTH columns. The
    context window is right-truncated or right-padded with zeros to exactly
    CONTEXT_LENGTH columns so callers can pass any ≥30-nt context.

    Inputs are upper-cased. 'N' decodes to all-zeros. Bases outside ACGTN
    raise ValueError.
    """
    import torch

    spacer_u = spacer.upper()
    context_u = target_context.upper()
    if len(spacer_u) != SPACER_LENGTH:
        raise ValueError(f"spacer must be {SPACER_LENGTH} nt; got {len(spacer_u)}")
    if len(context_u) < CONTEXT_LENGTH:
        raise ValueError(f"target_context must be ≥{CONTEXT_LENGTH} nt; got {len(context_u)}")
    context_u = context_u[:CONTEXT_LENGTH]

    tensor = torch.zeros((1, 4, SPACER_LENGTH + CONTEXT_LENGTH), dtype=torch.float32)

    for i, base in enumerate(spacer_u):
        if base == "N":
            continue
        idx = _BASE_INDEX.get(base)
        if idx is None:
            raise ValueError(f"unrecognized spacer base at position {i + 1}: {base!r}")
        tensor[0, idx, i] = 1.0

    for i, base in enumerate(context_u):
        if base == "N":
            continue
        idx = _BASE_INDEX.get(base)
        if idx is None:
            raise ValueError(f"unrecognized target_context base at position {i + 1}: {base!r}")
        tensor[0, idx, SPACER_LENGTH + i] = 1.0

    return tensor


def score_on_target(spacer: str, target_context: str) -> float:
    """Return the DeepMEns on-target activity prediction in [0, 1].

    Sigmoid of the model's scalar logit. Under the placeholder weights,
    this value is NOT biologically meaningful (see `IS_PLACEHOLDER`).
    """
    import torch

    model = get_deepmens_model()
    x = encode_inputs(spacer, target_context)
    with torch.no_grad():
        logits = model(x)
    flat = logits.reshape(-1)
    return float(torch.sigmoid(flat[0]).item())


def _DeepMEnsArchitecture() -> Any:  # noqa: N802 -- factory mimics a class name
    """Build the DeepMEns single-branch CNN+BiLSTM module on CPU.

    Topology (per Path-B spec):
        Conv1d(4 -> 32, k=3, padding=1) -> ReLU ->
        Conv1d(32 -> 64, k=3, padding=1) -> ReLU ->
        BiLSTM(input=64, hidden=32, num_layers=1, bidirectional=True) ->
        flatten -> Linear(2 * 32 * (SPACER_LENGTH + CONTEXT_LENGTH) -> 1)

    Output: shape (B, 1) logits.
    """
    import torch
    from torch import nn

    total_length = SPACER_LENGTH + CONTEXT_LENGTH

    class _DeepMEns(nn.Module):  # type: ignore[misc]  # nn.Module is Any (torch unstubbed)
        def __init__(self) -> None:
            super().__init__()
            self.conv1 = nn.Conv1d(in_channels=4, out_channels=32, kernel_size=3, padding=1)
            self.conv2 = nn.Conv1d(in_channels=32, out_channels=64, kernel_size=3, padding=1)
            self.lstm = nn.LSTM(
                input_size=64,
                hidden_size=32,
                num_layers=1,
                batch_first=True,
                bidirectional=True,
            )
            self.fc = nn.Linear(2 * 32 * total_length, 1)
            self.relu = nn.ReLU()

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            # x: (B, 4, L)
            h = self.relu(self.conv1(x))
            h = self.relu(self.conv2(h))
            h = h.transpose(1, 2)  # (B, L, C)
            h, _ = self.lstm(h)
            h = h.reshape(h.size(0), -1)
            return self.fc(h)

    return _DeepMEns()


def _materialize_placeholder_weights(target_path: Path | None = None) -> Path:
    """Write a deterministic untrained state_dict to `target_path`.

    Instantiates `_DeepMEnsArchitecture` under a fixed RNG seed
    (_PLACEHOLDER_SEED = 1731) and saves the state_dict via `torch.save`.
    Portable across platforms (CPU tensors only) and loaded by
    `get_deepmens_model()` via `weights_only=True`.

    If `target_path` is None, writes to the default
    `vendor/deepmens/weights.pt` location and creates parent dirs.
    """
    import torch

    if target_path is None:
        target_path = _resolve_weights_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(_PLACEHOLDER_SEED)
    module = _DeepMEnsArchitecture()
    torch.save(module.state_dict(), target_path)
    return target_path
