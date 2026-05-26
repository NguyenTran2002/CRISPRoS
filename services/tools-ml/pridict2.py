"""Local CPU PRIDICT2.0 pegRNA efficiency scorer.

Wraps a PyTorch reimplementation of the PRIDICT2.0 (Mathis 2024, doi
10.1038/s41587-024-02268-2) transformer-based pegRNA scorer.

Weights load lazily on first call -- /healthz stays dependency-free per
CLAUDE.md. The placeholder PRIDICT2.0 model is small (~1 MB resident);
first-call cost is dominated by the torch import.

Path B status (v1)
------------------
The upstream PRIDICT2 repository (github.com/uzh-dqbm-cmi/PRIDICT2) was
NOT vendored due to provenance / Untrusted-Code-Integration concerns at
Stage 2 author-time. v1 ships a faithful PyTorch reimplementation of
the published transformer-based architecture with UNTRAINED placeholder
weights (fixed RNG seed 1733). DO NOT INTERPRET SCORES AS BIOLOGICAL.

ePRIDICT (chromatin-modifier extension; github.com/Schwank-Lab/epridict)
is deferred unconditionally to v2. The output field
`e_pridict_chromatin_modifier` is always `None` in v1.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Final

import structlog

_logger = structlog.get_logger(__name__)

MODEL_ID: Final = "pridict2_v1"

# 4-letter DNA alphabet + 1 padding token. Padding index is 0; bases at 1..4.
_BASE_TOKEN: Final[dict[str, int]] = {"A": 1, "C": 2, "G": 3, "T": 4}
VOCAB_SIZE: Final = 5  # 0=pad, 1-4=ACGT
EMBED_DIM: Final = 32
NUM_HEADS: Final = 4
NUM_LAYERS: Final = 2
# Cap the concatenated (spacer+pbs+rt+context) sequence at MAX_LEN tokens.
MAX_LEN: Final = 128

# Flip to False when real upstream weights are vendored.
IS_PLACEHOLDER: Final = True

_PLACEHOLDER_SEED: Final = 1733

_model: Any = None


def get_pridict2_model() -> Any:
    """Lazy-load the PRIDICT2.0 placeholder model on the CPU device.

    Idempotent: the second call returns the cached `_model` without
    touching disk or re-importing torch.
    """
    global _model
    if _model is None:
        import torch

        weights_path = _resolve_weights_path()
        if IS_PLACEHOLDER and not weights_path.exists():
            _logger.info("pridict2_materializing_placeholder", path=str(weights_path))
            _materialize_placeholder_weights(weights_path)
        _logger.info(
            "pridict2_loading",
            path=str(weights_path),
            is_placeholder=IS_PLACEHOLDER,
        )
        module = _Pridict2Architecture()
        state = torch.load(
            weights_path,
            map_location=torch.device("cpu"),
            weights_only=True,
        )
        module.load_state_dict(state)
        module.eval()
        module.to(torch.device("cpu"))
        _model = module
        _logger.info("pridict2_loaded", is_placeholder=IS_PLACEHOLDER)
    return _model


def reset_pridict2_cache() -> None:
    """Test helper: drop the cached model."""
    global _model
    _model = None


def _resolve_weights_path() -> Path:
    """Return the path to the bundled PRIDICT2 weights file."""
    return Path(__file__).resolve().parent / "vendor" / "pridict2" / "weights.pt"


def encode_inputs(spacer: str, pbs: str, rt_template: str, target_context: str) -> Any:
    """Encode the four input strings into a single token tensor.

    Returns a torch.LongTensor of shape (1, MAX_LEN) on the CPU device.
    The four strings are concatenated in order (spacer + pbs +
    rt_template + target_context), upper-cased, mapped via _BASE_TOKEN,
    then truncated or right-padded with 0 to exactly MAX_LEN tokens.

    'N' and any base outside ACGT decode to 0 (pad / unknown).
    """
    import torch

    combined = (spacer + pbs + rt_template + target_context).upper()
    tokens = [_BASE_TOKEN.get(b, 0) for b in combined]
    if len(tokens) > MAX_LEN:
        tokens = tokens[:MAX_LEN]
    else:
        tokens = tokens + [0] * (MAX_LEN - len(tokens))
    return torch.tensor([tokens], dtype=torch.long)


def score_prime_edit(spacer: str, pbs: str, rt_template: str, target_context: str) -> float:
    """Return the PRIDICT2.0 efficiency prediction in [0, 1].

    Sigmoid of the model's scalar logit. Under the placeholder weights,
    this value is NOT biologically meaningful (see `IS_PLACEHOLDER`).
    """
    import torch

    model = get_pridict2_model()
    x = encode_inputs(spacer, pbs, rt_template, target_context)
    with torch.no_grad():
        logits = model(x)
    flat = logits.reshape(-1)
    return float(torch.sigmoid(flat[0]).item())


def _Pridict2Architecture() -> Any:  # noqa: N802 -- factory mimics a class name
    """Build the PRIDICT2.0 transformer placeholder module on CPU.

    Topology (per Path-B spec):
        Embedding(VOCAB_SIZE, EMBED_DIM) + sinusoidal positional encoding ->
        TransformerEncoder(num_layers=NUM_LAYERS, nhead=NUM_HEADS, d_model=EMBED_DIM)
        -> mean pool over sequence dim -> Linear(EMBED_DIM -> 1)

    Output: shape (B, 1) logits.
    """
    import torch
    from torch import nn

    class _PositionalEncoding(nn.Module):  # type: ignore[misc]
        def __init__(self, d_model: int, max_len: int) -> None:
            super().__init__()
            # Standard sinusoidal positional encoding (Vaswani et al. 2017).
            pe = torch.zeros(max_len, d_model)
            position = torch.arange(0, max_len, dtype=torch.float32).unsqueeze(1)
            div_term = torch.exp(
                torch.arange(0, d_model, 2, dtype=torch.float32) * (-math.log(10000.0) / d_model)
            )
            pe[:, 0::2] = torch.sin(position * div_term)
            pe[:, 1::2] = torch.cos(position * div_term)
            self.register_buffer("pe", pe.unsqueeze(0))

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            return x + self.pe[:, : x.size(1)]

    class _Pridict2(nn.Module):  # type: ignore[misc]
        def __init__(self) -> None:
            super().__init__()
            self.embed = nn.Embedding(
                num_embeddings=VOCAB_SIZE, embedding_dim=EMBED_DIM, padding_idx=0
            )
            self.pos_enc = _PositionalEncoding(d_model=EMBED_DIM, max_len=MAX_LEN)
            encoder_layer = nn.TransformerEncoderLayer(
                d_model=EMBED_DIM,
                nhead=NUM_HEADS,
                dim_feedforward=EMBED_DIM * 2,
                dropout=0.0,
                batch_first=True,
            )
            self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=NUM_LAYERS)
            self.head = nn.Linear(EMBED_DIM, 1)

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            # x: (B, L) longs
            mask = x == 0  # True where padding
            h = self.embed(x)  # (B, L, D)
            h = self.pos_enc(h)
            h = self.encoder(h, src_key_padding_mask=mask)
            # Mean-pool over non-pad positions.
            valid = (~mask).unsqueeze(-1).to(h.dtype)  # (B, L, 1)
            denom = valid.sum(dim=1).clamp(min=1.0)
            pooled = (h * valid).sum(dim=1) / denom
            return self.head(pooled)

    return _Pridict2()


def _materialize_placeholder_weights(target_path: Path | None = None) -> Path:
    """Write a deterministic untrained state_dict to `target_path`."""
    import torch

    if target_path is None:
        target_path = _resolve_weights_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(_PLACEHOLDER_SEED)
    module = _Pridict2Architecture()
    torch.save(module.state_dict(), target_path)
    return target_path
