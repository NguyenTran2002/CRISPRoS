"""Tests for /tools/design_epegrna_linker.

RNAfold subprocess is mocked. No real ViennaRNA invocation.
"""

from __future__ import annotations

import subprocess
from collections.abc import Iterator
from typing import Any

import pytest
from app import app
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _completed(
    stdout: str,
    *,
    returncode: int = 0,
    stderr: str = "",
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=["RNAfold", "--noPS"],
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


def _install_rnafold(
    monkeypatch: pytest.MonkeyPatch,
    responses: list[str],
    *,
    returncode: int = 0,
) -> dict[str, int]:
    """Patch subprocess.run inside peglit_client to return canned RNAfold
    output. `responses` is consumed sequentially; if exhausted the last
    entry is reused.
    """
    counter = {"calls": 0}

    def _fake_run(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        counter["calls"] += 1
        idx = min(counter["calls"] - 1, len(responses) - 1)
        return _completed(responses[idx], returncode=returncode)

    monkeypatch.setattr("peglit_client.subprocess.run", _fake_run)
    return counter


# Sample RNAfold output. Format: line 1 = input echoed, line 2 = structure + (mfe).
def _make_rnafold_output(sequence: str, structure: str, mfe: float) -> str:
    return f"{sequence}\n{structure} ({mfe:.2f})\n"


# Extension used across tests: a 15-nt PBS+RT for HBB E6V (made-up but
# valid DNA).
_EXTENSION = "TGAGGAGAAGTCTGC"  # 15 nt
_LINKER_LEN = 8


def test_happy_path_returns_candidates(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    # Build outputs that vary in MFE so we can check ordering. Total
    # length of input to RNAfold = extension(15) + linker(8) + motif anchor.
    # Structures: no clash — pairings entirely within the motif region
    # (positions >= 15 + 8 = 23).
    outputs = []
    mfes = [-12.5, -8.2, -15.0, -10.1, -7.5, -13.3, -9.0, -11.7, -14.2, -6.8, -10.5, -9.5]
    for mfe in mfes:
        # Structure: 23 dots (extension + linker) then a long stem in the motif.
        struct = "." * 23 + "(" * 18 + ")" * 19
        # length total ~ 60
        outputs.append(_make_rnafold_output("N" * 60, struct[:60], mfe))
    counter = _install_rnafold(monkeypatch, outputs)

    resp = client.post(
        "/tools/design_epegrna_linker",
        json={
            "pegrna_3prime_extension": _EXTENSION,
            "scaffold": "tevopreQ1",
            "linker_length": _LINKER_LEN,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert counter["calls"] == 12  # _DEFAULT_N_CANDIDATES
    assert "v1_fallback_implementation" in body["notes"]
    assert body["scaffold"] == "tevopreQ1"
    assert body["pegrna_3prime_extension"] == _EXTENSION
    assert 1 <= len(body["candidates"]) <= 20

    # Sorted by MFE ascending (more-negative first).
    received = [c["mfe_kcal_per_mol"] for c in body["candidates"]]
    assert received == sorted(received)
    assert received[0] == min(mfes)
    # Each candidate's full_3prime_extension_with_linker is extension + linker.
    for cand in body["candidates"]:
        assert cand["full_3prime_extension_with_linker"].startswith(_EXTENSION)
        assert len(cand["linker"]) == _LINKER_LEN
        assert cand["full_3prime_extension_with_linker"] == _EXTENSION + cand["linker"]
        # No-clash structures: all candidates report no clash.
        assert cand["has_structural_clash"] is False


def test_structural_clash_detected(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """A structure that base-pairs PBS/RT bases (indices < 23) with motif
    bases (indices >= 23) sets has_structural_clash=True."""
    # extension(15) + linker(8) = 23. We force a "(" at position 5 (inside
    # PBS+RT) closed by a ")" at position 40 (inside motif anchor).
    seq_len = 60
    structure = list("." * seq_len)
    structure[5] = "("
    structure[40] = ")"
    clash_structure = "".join(structure)

    # Use a single canned output for all candidates so we only need to
    # check the clash flag.
    outputs = [_make_rnafold_output("N" * seq_len, clash_structure, -10.0)]
    _install_rnafold(monkeypatch, outputs * 12)

    resp = client.post(
        "/tools/design_epegrna_linker",
        json={
            "pegrna_3prime_extension": _EXTENSION,
            "scaffold": "tevopreQ1",
            "linker_length": _LINKER_LEN,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["candidates"]) >= 1
    assert all(c["has_structural_clash"] is True for c in body["candidates"])


def test_no_clash_when_pairing_inside_pbs_rt(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Pairings entirely within the extension (PBS hairpin) are NOT
    treated as clashes — pegLIT cares about extension-vs-motif pairing."""
    seq_len = 60
    structure = list("." * seq_len)
    # Pair indices 2 and 12, both inside the 15-nt extension.
    structure[2] = "("
    structure[12] = ")"
    inner_structure = "".join(structure)

    outputs = [_make_rnafold_output("N" * seq_len, inner_structure, -10.0)] * 12
    _install_rnafold(monkeypatch, outputs)

    resp = client.post(
        "/tools/design_epegrna_linker",
        json={
            "pegrna_3prime_extension": _EXTENSION,
            "scaffold": "tevopreQ1",
            "linker_length": _LINKER_LEN,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert all(c["has_structural_clash"] is False for c in body["candidates"])


def test_rnafold_missing_returns_note(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def _missing(*args: Any, **kwargs: Any) -> Any:
        raise FileNotFoundError("RNAfold")

    monkeypatch.setattr("peglit_client.subprocess.run", _missing)
    resp = client.post(
        "/tools/design_epegrna_linker",
        json={
            "pegrna_3prime_extension": _EXTENSION,
            "scaffold": "tevopreQ1",
            "linker_length": _LINKER_LEN,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["candidates"] == []
    assert "rnafold_not_installed" in body["notes"]
    assert "v1_fallback_implementation" in body["notes"]


def test_rnafold_failure_surfaces_remote_dispatch_error(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RNAfold returning non-zero raises -> route translates to HTTP 500."""

    def _bad(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        return _completed("", returncode=1, stderr="RNAfold blew up")

    monkeypatch.setattr("peglit_client.subprocess.run", _bad)
    resp = client.post(
        "/tools/design_epegrna_linker",
        json={
            "pegrna_3prime_extension": _EXTENSION,
            "scaffold": "tevopreQ1",
            "linker_length": _LINKER_LEN,
        },
    )
    assert resp.status_code == 500
    body = resp.json()
    assert "rnafold" in body["detail"].lower()


def test_invalid_extension_rejected(client: TestClient) -> None:
    resp = client.post(
        "/tools/design_epegrna_linker",
        json={
            "pegrna_3prime_extension": "X",  # too short + bad char
            "scaffold": "tevopreQ1",
        },
    )
    assert resp.status_code == 422


def test_registration_present() -> None:
    """Tool registers into REGISTRY and is gated to prime_editing only."""
    import shared.design_tools  # noqa: F401
    from shared.tool_registry import REGISTRY

    assert "design_epegrna_linker" in REGISTRY
    spec = REGISTRY["design_epegrna_linker"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"prime_editing"})
