"""Validate that produced weights load cleanly into the CRISPRoS architectures.

Run this AFTER training. It:
  1. Instantiates CrisprM() and DeepMEns() (CRISPRoS-shape).
  2. Loads each `artifacts/weights/*.pt` via `weights_only=True`.
  3. Asserts the state_dict keys + shapes match (strict=True).
  4. Runs a single forward pass to confirm tensor ops fire.

Exits non-zero on any mismatch with a concrete diff. This is the contract
that the CRISPRoS-side IS_PLACEHOLDER=False flip is safe.
"""

from __future__ import annotations

import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.crispr_m.architecture import ALIGNED_LENGTH, CrisprM  # noqa: E402
from src.deepmens.architecture import DeepMEns, TOTAL_LENGTH  # noqa: E402


def _diff_state_dicts(produced: dict, expected: dict, label: str) -> list[str]:
    issues: list[str] = []
    p_keys = set(produced.keys())
    e_keys = set(expected.keys())
    extra = p_keys - e_keys
    missing = e_keys - p_keys
    if extra:
        issues.append(f"{label}: extra keys in produced state_dict: {sorted(extra)}")
    if missing:
        issues.append(f"{label}: missing keys in produced state_dict: {sorted(missing)}")
    for k in sorted(p_keys & e_keys):
        if tuple(produced[k].shape) != tuple(expected[k].shape):
            issues.append(
                f"{label}: shape mismatch for {k}: produced {tuple(produced[k].shape)} vs "
                f"expected {tuple(expected[k].shape)}"
            )
    return issues


def validate_crispr_m() -> list[str]:
    weights_path = ROOT / "artifacts" / "weights" / "crispr_m_ensemble.pt"
    if not weights_path.exists():
        return [f"crispr_m: weights file missing: {weights_path}"]

    model = CrisprM()
    expected = model.state_dict()
    produced = torch.load(weights_path, map_location="cpu", weights_only=True)

    issues = _diff_state_dicts(produced, expected, "crispr_m")
    if issues:
        return issues

    try:
        model.load_state_dict(produced, strict=True)
    except Exception as exc:
        return [f"crispr_m: load_state_dict(strict=True) failed: {exc!r}"]

    # Forward-pass smoke.
    model.eval()
    with torch.no_grad():
        y = model(torch.zeros((2, 8, ALIGNED_LENGTH)))
    if tuple(y.shape) != (2, 1):
        return [f"crispr_m: forward output shape {tuple(y.shape)} != (2, 1)"]
    print(f"crispr_m: OK ({len(produced)} tensors loaded; forward output (2, 1))")
    return []


def validate_deepmens() -> list[str]:
    weights_path = ROOT / "artifacts" / "weights" / "deepmens_ensemble.pt"
    if not weights_path.exists():
        return [f"deepmens: weights file missing: {weights_path}"]

    model = DeepMEns()
    expected = model.state_dict()
    produced = torch.load(weights_path, map_location="cpu", weights_only=True)

    issues = _diff_state_dicts(produced, expected, "deepmens")
    if issues:
        return issues

    try:
        model.load_state_dict(produced, strict=True)
    except Exception as exc:
        return [f"deepmens: load_state_dict(strict=True) failed: {exc!r}"]

    model.eval()
    with torch.no_grad():
        y = model(torch.zeros((2, 4, TOTAL_LENGTH)))
    if tuple(y.shape) != (2, 1):
        return [f"deepmens: forward output shape {tuple(y.shape)} != (2, 1)"]
    print(f"deepmens: OK ({len(produced)} tensors loaded; forward output (2, 1))")
    return []


def main() -> int:
    issues = validate_crispr_m() + validate_deepmens()
    if issues:
        print("\n=== Validation FAILED ===")
        for i in issues:
            print(f"  - {i}")
        return 1
    print("\n=== Validation OK — weights are CRISPRoS-compatible ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
