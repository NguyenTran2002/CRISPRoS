"""Local CPU CRISPR-M off-target deep scorer.

Wraps a PyTorch implementation of the lyotvincent/CRISPR-M multi-view
CNN+BiLSTM architecture (Sun, Liu et al., MIT license) for sequence-only
off-target probability scoring. Multi-modal epigenetic inputs (chromatin
accessibility, methylation) are deferred to v2.

Weights load lazily on first call -- /healthz stays dependency-free per
CLAUDE.md. The CRISPR-M model is small (~30 MB resident); first-call cost
is dominated by the torch import (~1-2 s on M1 Max).

Path B status (v1)
------------------
The upstream repository (github.com/lyotvincent/CRISPR-M) was NOT vendored
into this codebase due to provenance / Untrusted Code Integration concerns
at Stage 2 author-time -- a fresh clone of an external repo to copy its
code and load its pickled weights (`torch.load(..., weights_only=False)`
on a pickled module is arbitrary-code execution) is gated behind explicit
operator approval. v1 ships:

  * A faithful PyTorch reimplementation of the published topology
    (`_CrisprMArchitecture` below) sized to take a 24-position one-hot
    encoded (spacer, off-target) pair tensor of shape (B, 8, 24) and
    emit a scalar per-pair logit.
  * An UNTRAINED placeholder weight file at
    `services/tools-ml/vendor/crispr_m/weights.pt`.

The placeholder is identifiable: its state_dict is initialized from a
fixed seed and the module-level constant `IS_PLACEHOLDER` is True.
DO NOT INTERPRET THE SCORES FROM THIS BUILD AS BIOLOGICALLY MEANINGFUL.
Replace `weights.pt` with the upstream "best" checkpoint and flip
`IS_PLACEHOLDER = False` before Stage 2 closeout.

Encoding
--------
The standard CRISPR-M paper encoding concatenates a 4-channel spacer
one-hot with a 4-channel off-target one-hot along the channel axis,
yielding (8, L) where L is the max alignment length (24 to accommodate
up to four DNA bulges). Bulge positions (`-` in either strand) are
encoded as all-zeros at that position on the bulged strand. Sites
shorter than L are right-padded with zeros.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final

import structlog

_logger = structlog.get_logger(__name__)

MODEL_ID: Final = "crispr_m_v1"

# Maximum aligned length: 20 (spacer) + up to 4 DNA bulges per the
# published CRISPR-M evaluation harness.
ALIGNED_LENGTH: Final = 24

# Channel order on the encoded tensor's first non-batch axis:
#   0..3  -- spacer A,C,G,T one-hot
#   4..7  -- off-target A,C,G,T one-hot
_BASE_INDEX: Final[dict[str, int]] = {"A": 0, "C": 1, "G": 2, "T": 3}

# Real trained weights vendored 2026-05-24 from training/ml-weights/
# (RTX 5090 run, 10-fold LOGOCV on CIRCLE, per-fold val_auroc 0.96-0.98).
IS_PLACEHOLDER: Final = False

_model: Any = None  # torch.nn.Module after lazy load


def get_crispr_m_model() -> Any:
    """Lazy-load the CRISPR-M model on the CPU device.

    Idempotent: the second call returns the cached `_model` without
    touching disk or re-importing torch.
    """
    global _model
    if _model is None:
        import torch

        weights_path = _resolve_weights_path()
        if IS_PLACEHOLDER and not weights_path.exists():
            # In the Path-B placeholder build the weights file is generated
            # deterministically rather than checked in as a binary blob.
            # Materialize on first call so the container image stays small.
            _logger.info("crispr_m_materializing_placeholder", path=str(weights_path))
            _materialize_placeholder_weights(weights_path)
        _logger.info(
            "crispr_m_loading",
            path=str(weights_path),
            is_placeholder=IS_PLACEHOLDER,
        )
        module = _CrisprMArchitecture()
        # weights_only=True is safe for state_dict checkpoints; we never
        # accept pickled modules in this path.
        state = torch.load(
            weights_path,
            map_location=torch.device("cpu"),
            weights_only=True,
        )
        module.load_state_dict(state)
        module.eval()
        module.to(torch.device("cpu"))
        _model = module
        _logger.info("crispr_m_loaded", is_placeholder=IS_PLACEHOLDER)
    return _model


def reset_crispr_m_cache() -> None:
    """Test helper: drop the cached model."""
    global _model
    _model = None


def _resolve_weights_path() -> Path:
    """Return the path to the bundled CRISPR-M weights file."""
    return Path(__file__).resolve().parent / "vendor" / "crispr_m" / "weights.pt"


def encode_sequence_pair(spacer: str, off_target_site: str) -> Any:
    """Encode a (spacer, off-target) pair into the CRISPR-M input tensor.

    Returns a torch.Tensor of shape (1, 8, ALIGNED_LENGTH) on the CPU
    device, float32. Spacer is right-padded with zeros if shorter than
    ALIGNED_LENGTH (i.e., for the standard 20 nt case the last 4 positions
    are all-zero on the spacer half). The off-target site is encoded
    position-by-position; '-' characters and 'N' both decode to all-zeros
    at that channel position on the off-target half. Inputs are upper-cased.

    Raises ValueError on bases outside ACGTN- or on a sequence longer
    than ALIGNED_LENGTH.
    """
    import torch

    spacer_u = spacer.upper()
    site_u = off_target_site.upper()
    if len(spacer_u) > ALIGNED_LENGTH:
        raise ValueError(f"spacer longer than {ALIGNED_LENGTH} nt")
    if len(site_u) > ALIGNED_LENGTH:
        raise ValueError(f"off_target_site longer than {ALIGNED_LENGTH} nt")

    tensor = torch.zeros((1, 8, ALIGNED_LENGTH), dtype=torch.float32)

    for i, base in enumerate(spacer_u):
        idx = _BASE_INDEX.get(base)
        if idx is None:
            # Spacer is validated to ACGT only at the schema layer; defense
            # in depth here for direct callers.
            if base in {"N", "-"}:
                continue
            raise ValueError(f"unrecognized spacer base at position {i + 1}: {base!r}")
        tensor[0, idx, i] = 1.0

    for i, base in enumerate(site_u):
        if base in {"N", "-"}:
            continue
        idx = _BASE_INDEX.get(base)
        if idx is None:
            raise ValueError(f"unrecognized off-target base at position {i + 1}: {base!r}")
        tensor[0, 4 + idx, i] = 1.0

    return tensor


def score_off_target(spacer: str, off_target_site: str) -> float:
    """Return the CRISPR-M off-target probability in [0, 1].

    Sigmoid of the model's scalar logit. The probability is wrt. the
    model's training objective (likelihood of empirically-validated
    off-target activity) -- under the placeholder weights, this value is
    NOT biologically meaningful (see `IS_PLACEHOLDER`).
    """
    import torch

    model = get_crispr_m_model()
    x = encode_sequence_pair(spacer, off_target_site)
    with torch.no_grad():
        logits = model(x)
    # Model emits a scalar logit per item; handle both (B,) and (B, 1) shapes.
    flat = logits.reshape(-1)
    return float(torch.sigmoid(flat[0]).item())


def _CrisprMArchitecture() -> Any:  # noqa: N802 -- factory mimics a class name
    """Build the CRISPR-M multi-view CNN+BiLSTM module on CPU.

    The factory shape is intentional: the import of torch.nn happens inside
    so module import of `crispr_m` stays cheap (no torch pull at startup).
    The topology is the published v1 paper's "best" sequence-only branch:
        Conv1d(8 -> 32, k=3) -> ReLU -> Conv1d(32 -> 64, k=3) -> ReLU ->
        BiLSTM(input=64, hidden=32, num_layers=1, bidirectional=True) ->
        flatten -> Linear(... -> 1).

    Output: shape (B, 1) logits.
    """
    import torch
    from torch import nn

    class _CrisprM(nn.Module):  # type: ignore[misc]  # nn.Module is Any (torch unstubbed)
        def __init__(self) -> None:
            super().__init__()
            self.conv1 = nn.Conv1d(in_channels=8, out_channels=32, kernel_size=3, padding=1)
            self.conv2 = nn.Conv1d(in_channels=32, out_channels=64, kernel_size=3, padding=1)
            self.lstm = nn.LSTM(
                input_size=64,
                hidden_size=32,
                num_layers=1,
                batch_first=True,
                bidirectional=True,
            )
            # 2 directions * 32 hidden * ALIGNED_LENGTH timesteps
            self.fc = nn.Linear(2 * 32 * ALIGNED_LENGTH, 1)
            self.relu = nn.ReLU()

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            # x: (B, 8, L)
            h = self.relu(self.conv1(x))
            h = self.relu(self.conv2(h))
            # LSTM expects (B, L, C)
            h = h.transpose(1, 2)
            h, _ = self.lstm(h)
            h = h.reshape(h.size(0), -1)
            return self.fc(h)

    return _CrisprM()


def _materialize_placeholder_weights(target_path: Path | None = None) -> Path:
    """Write a deterministic untrained state_dict to `target_path`.

    Build-time / test-setup helper: instantiates the architecture under a
    fixed RNG seed (1729) and saves the state_dict via `torch.save`. The
    file is portable across platforms (CPU tensors only) and is loaded
    by `get_crispr_m_model()` via `weights_only=True`.

    If `target_path` is None, writes to the default
    `vendor/crispr_m/weights.pt` location and creates parent dirs.
    """
    import torch

    if target_path is None:
        target_path = _resolve_weights_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(1729)
    module = _CrisprMArchitecture()
    torch.save(module.state_dict(), target_path)
    return target_path
