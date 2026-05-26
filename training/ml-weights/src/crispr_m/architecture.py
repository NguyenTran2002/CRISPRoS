"""CRISPR-M architecture matching CRISPRoS services/tools-ml/crispr_m.py exactly.

Topology (Conv1d-Conv1d-BiLSTM-Linear) and shapes are byte-identical to the
CRISPRoS-side `_CrisprMArchitecture`. The state_dict produced by training this
module loads directly into the CRISPRoS module via `load_state_dict(state)`.

If you change the topology here, you MUST also change it in
services/tools-ml/crispr_m.py and bump CRISPRoS-side IS_PLACEHOLDER handling.
"""

from __future__ import annotations

import torch
from torch import nn

ALIGNED_LENGTH = 24

_BASE_INDEX = {"A": 0, "C": 1, "G": 2, "T": 3}


class CrisprM(nn.Module):
    """Multi-view CNN+BiLSTM. Input (B, 8, 24); output (B, 1) logits."""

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
        self.fc = nn.Linear(2 * 32 * ALIGNED_LENGTH, 1)
        self.relu = nn.ReLU()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = self.relu(self.conv1(x))
        h = self.relu(self.conv2(h))
        h = h.transpose(1, 2)
        h, _ = self.lstm(h)
        h = h.reshape(h.size(0), -1)
        return self.fc(h)


def encode_pair(spacer: str, off_target: str) -> torch.Tensor:
    """(spacer, off_target) -> tensor (1, 8, 24) float32, CPU.

    Mirrors CRISPRoS services/tools-ml/crispr_m.py:encode_sequence_pair byte for
    byte. Right-pads with zeros; '-' / '_' / 'N' all decode to all-zero columns
    on the relevant strand.
    """
    spacer_u = spacer.upper()
    site_u = off_target.upper()
    if len(spacer_u) > ALIGNED_LENGTH:
        raise ValueError(f"spacer longer than {ALIGNED_LENGTH} nt")
    if len(site_u) > ALIGNED_LENGTH:
        raise ValueError(f"off_target longer than {ALIGNED_LENGTH} nt")

    tensor = torch.zeros((1, 8, ALIGNED_LENGTH), dtype=torch.float32)
    for i, base in enumerate(spacer_u):
        if base in {"N", "-", "_"}:
            continue
        idx = _BASE_INDEX.get(base)
        if idx is None:
            raise ValueError(f"unrecognized spacer base at position {i + 1}: {base!r}")
        tensor[0, idx, i] = 1.0
    for i, base in enumerate(site_u):
        if base in {"N", "-", "_"}:
            continue
        idx = _BASE_INDEX.get(base)
        if idx is None:
            raise ValueError(f"unrecognized off-target base at position {i + 1}: {base!r}")
        tensor[0, 4 + idx, i] = 1.0
    return tensor
