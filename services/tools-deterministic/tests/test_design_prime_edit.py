"""Tests for the design_prime_edit endpoint (Path-B v1 fallback)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app import app
from fastapi.testclient import TestClient
from tools import design_prime_edit as dpe


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _make_window_around(pre: str, ref: str, post: str, *, alt: str) -> dpe._ContextWindow:
    sequence = (pre + ref + post).upper()
    return dpe._ContextWindow(
        sequence=sequence,
        variant_offset=len(pre),
        ref_allele=ref.upper(),
        alt_allele=alt.upper(),
    )


def test_happy_path_yields_candidates(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """HBB E6V (NM_000518.5:c.20A>T). Hand-authored window includes a clear
    NGG protospacer downstream of the variant on the + strand."""
    # Place an NGG PAM 6 nt 3' of the variant so the nick falls 3 nt 5' of
    # the PAM (i.e., 3 nt 3' of the variant). Provide ample 5' flank for
    # the 20 nt spacer and 13 nt PBS.
    pre = "GTAACGGCAGACTTCTCCTCAGGAGTCAGGTGCACCATGGTGCATCTGACT"
    ref = "A"
    post = "CCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGAT"
    window = _make_window_around(pre, ref, post, alt="T")

    def _fake_fetch(parsed: dpe._ParsedHgvs, gene_symbol: str) -> dpe._ContextWindow:
        assert parsed.transcript == "NM_000518.5"
        assert parsed.position == 20
        assert parsed.ref == "A"
        assert parsed.alt == "T"
        assert gene_symbol == "HBB"
        return window

    monkeypatch.setattr(dpe, "_fetch_context_window", _fake_fetch)

    resp = client.post(
        "/tools/design_prime_edit",
        json={"target_variant_hgvs": "NM_000518.5:c.20A>T", "gene_symbol": "HBB"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["target_variant_hgvs"] == "NM_000518.5:c.20A>T"
    assert body["gene_symbol"] == "HBB"
    assert body["note"] == "v1_fallback_implementation"
    assert len(body["pegrnas"]) >= 1

    # Every pegRNA should have populated fields.
    for peg in body["pegrnas"]:
        assert len(peg["spacer"]) == 20
        assert len(peg["pbs"]) == dpe.DEFAULT_PBS_LEN
        assert len(peg["rt_template"]) == dpe.DEFAULT_RT_LEN
        assert peg["strand"] in {"+", "-"}
        assert peg["pam"][1:] == "GG"
        assert 1 <= peg["nick_to_edit_distance"] <= dpe.DEFAULT_RT_LEN
        # full_extension = rt_template + pbs (3' extension added to scaffold)
        assert peg["full_extension"] == peg["rt_template"] + peg["pbs"]

    # Sorted by nick-to-edit distance ascending.
    distances = [p["nick_to_edit_distance"] for p in body["pegrnas"]]
    assert distances == sorted(distances)


def test_no_pam_in_window_returns_empty_with_note(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A window without any NGG PAM near the variant returns no pegRNAs."""
    # Build a window where neither strand has an NGG within range.
    # Strand-symmetric pattern: ATATATATAT... has no GG on + and no GG on -
    # (since AT reverse-complement is AT).
    pre = "ATATATATATATATATATATATATATATATATATAT"  # 36 nt
    ref = "A"
    post = "TATATATATATATATATATATATATATATATATATA"  # 36 nt
    window = _make_window_around(pre, ref, post, alt="C")

    monkeypatch.setattr(dpe, "_fetch_context_window", lambda parsed, gene: window)

    resp = client.post(
        "/tools/design_prime_edit",
        json={"target_variant_hgvs": "NM_999999.1:c.10A>C", "gene_symbol": "FAKE"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["pegrnas"] == []
    assert body["note"] == "no_NGG_protospacer_within_window_of_variant"


def test_indel_hgvs_returns_empty_with_note(client: TestClient) -> None:
    """Indels are not supported in the v1 fallback; the route surfaces a
    structured note rather than attempting to design pegRNAs."""
    resp = client.post(
        "/tools/design_prime_edit",
        json={
            "target_variant_hgvs": "NM_000518.5:c.20delA",
            "gene_symbol": "HBB",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["pegrnas"] == []
    assert body["note"] == "indels_not_supported_in_v1_fallback"


def test_unresolvable_hgvs_returns_empty(client: TestClient) -> None:
    """A wholly unrecognized HGVS string yields an empty list + note."""
    resp = client.post(
        "/tools/design_prime_edit",
        json={"target_variant_hgvs": "garbage", "gene_symbol": "HBB"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["pegrnas"] == []
    assert body["note"] == "unrecognized_hgvs_format_in_v1_fallback"


def test_no_genomic_resolver_default(client: TestClient) -> None:
    """Without a monkeypatch, the default seam raises and the route emits
    the v1-no-resolver note."""
    resp = client.post(
        "/tools/design_prime_edit",
        json={"target_variant_hgvs": "NM_000518.5:c.20A>T", "gene_symbol": "HBB"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["pegrnas"] == []
    assert body["note"] == "v1_fallback_no_genomic_resolver_available"


def test_registration_present() -> None:
    """Tool registers into REGISTRY when shared.design_tools is imported."""
    import shared.design_tools  # noqa: F401  -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY

    assert "design_prime_edit" in REGISTRY
    spec = REGISTRY["design_prime_edit"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"prime_editing"})
    # Sibling prime-editing scorer is also in the registry (called by the prelude).
    assert "score_off_targets_cfd" in REGISTRY
    assert "prime_editing" in REGISTRY["score_off_targets_cfd"].strategy_classes
