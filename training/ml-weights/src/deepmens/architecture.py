"""DeepMEns architecture matching CRISPRoS services/tools-ml/deepmens.py exactly.

Input (B, 4, 50) — 20-nt spacer one-hot in cols 0..19, 30-nt context in cols 20..49.
Output (B, 1) logits. Byte-identical to CRISPRoS-side `_DeepMEnsArchitecture`.

ARCHITECTURE NOTE — see PATCHES.md. The published DeepMEns trains on a 21-mer
sgRNA alone (no context window). The CRISPRoS-side reimplementation extends the
input to 50 cols (spacer + context) for symmetry with off-target tools. When
training against the upstream WT/HF1/esp datasets the context columns are
zero-padded; the model learns to ignore those columns. The resulting weights
are biologically faithful to DeepMEns-published only on the spacer half of the
input space.
"""

from __future__ import annotations

import torch
from torch import nn

SPACER_LENGTH = 20
CONTEXT_LENGTH = 30
TOTAL_LENGTH = SPACER_LENGTH + CONTEXT_LENGTH

_BASE_INDEX = {"A": 0, "C": 1, "G": 2, "T": 3}


class DeepMEns(nn.Module):
    """Single-branch CNN+BiLSTM. Input (B, 4, 50); output (B, 1) logits."""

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
        self.fc = nn.Linear(2 * 32 * TOTAL_LENGTH, 1)
        self.relu = nn.ReLU()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = self.relu(self.conv1(x))
        h = self.relu(self.conv2(h))
        h = h.transpose(1, 2)
        h, _ = self.lstm(h)
        h = h.reshape(h.size(0), -1)
        return self.fc(h)


def encode_inputs(spacer: str, target_context: str | None = None) -> torch.Tensor:
    """(spacer, target_context) -> tensor (1, 4, 50) float32, CPU.

    Mirrors CRISPRoS services/tools-ml/deepmens.py:encode_inputs. When
    target_context is None or shorter than CONTEXT_LENGTH the missing
    positions remain zero (the model trained on the upstream WT/HF1/esp
    datasets is trained with target_context=None throughout — context
    columns are always zero — and so it learns to ignore them).

    spacer: must be exactly SPACER_LENGTH nt (20). When fed a 21-mer from
    the DeepMEns upstream data, callers strip the final base BEFORE
    calling this function.
    """
    spacer_u = spacer.upper()
    if len(spacer_u) != SPACER_LENGTH:
        raise ValueError(f"spacer must be {SPACER_LENGTH} nt; got {len(spacer_u)}")

    tensor = torch.zeros((1, 4, TOTAL_LENGTH), dtype=torch.float32)
    for i, base in enumerate(spacer_u):
        if base == "N":
            continue
        idx = _BASE_INDEX.get(base)
        if idx is None:
            raise ValueError(f"unrecognized spacer base at position {i + 1}: {base!r}")
        tensor[0, idx, i] = 1.0

    if target_context is not None:
        ctx = target_context.upper()[:CONTEXT_LENGTH]
        for i, base in enumerate(ctx):
            if base == "N":
                continue
            idx = _BASE_INDEX.get(base)
            if idx is None:
                raise ValueError(f"unrecognized context base at position {i + 1}: {base!r}")
            tensor[0, idx, SPACER_LENGTH + i] = 1.0
    return tensor
