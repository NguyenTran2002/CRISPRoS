"""Tests for the design_base_edit endpoint and the heuristic scorer.

v1 ships a deterministic rule-based heuristic (`deepbe.IS_HEURISTIC`).
There is no model cache to reset and no torch dependency — tests run
against the real heuristic. A `_install_fake_score` helper is provided
for tests that want to assert ranking/wiring independent of the rule
values.
"""

from __future__ import annotations

from collections.abc import Iterator

import deepbe as deepbe_module
import pytest
from app import app
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def _install_fake_score(
    monkeypatch: pytest.MonkeyPatch,
    *,
    efficiency: float,
    purity: float,
) -> dict[str, int]:
    """Replace `deepbe.score_base_edit` with a constant returner.

    Used by tests that only care about enumeration / ranking / wiring
    and not the heuristic rule values.
    """
    call_counts: dict[str, int] = {"score": 0}

    def _fake_score(
        spacer: str, chemistry: str, edit_position_in_spacer: int
    ) -> tuple[float, float]:
        call_counts["score"] += 1
        return efficiency, purity

    monkeypatch.setattr(deepbe_module, "score_base_edit", _fake_score)
    return call_counts


def test_happy_path_abe(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """ABE: edit_position falls inside positions 4-8 of at least one spacer,
    with at least one NGG PAM available downstream."""
    _install_fake_score(monkeypatch, efficiency=0.7, purity=0.55)
    # 40-nt region: positions 1..40. Edit position 10 (an 'A').
    # Need NGG PAMs at strand positions such that an enumerated spacer
    # places edit_pos in window [4,8] AND ends just before an NGG.
    # For sense-strand edit_pos=10, spacer-start s in [3, 7]; PAM at
    # positions [s+20, s+22]. Plant NGGs at sense positions 23..25 (s=3)
    # and 27..29 (s=7) by constructing a region with several "GG" runs.
    region40 = "CCCAAGGGGAAGGGGGGCCCCCAGGGGAGGGCGGGGTTGG"
    assert len(region40) == 40
    edit_position = 10  # 1-based; region40[9] = 'A'
    assert region40[edit_position - 1] == "A"

    resp = client.post(
        "/tools/design_base_edit",
        json={
            "target_region_sequence": region40,
            "edit_position": edit_position,
            "base_editor_chemistry": "ABE",
            "cas_nickase": "SpCas9",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["target_region_sequence"] == region40
    assert body["edit_position"] == edit_position
    assert body["base_editor_chemistry"] == "ABE"
    assert body["cas_nickase"] == "SpCas9"
    candidates = body["candidates"]
    assert len(candidates) >= 1
    assert len(candidates) <= 5
    for cand in candidates:
        assert len(cand["spacer"]) == 20
        assert len(cand["pam"]) == 3
        assert cand["strand"] in {"+", "-"}
        # NGG PAM filter.
        assert cand["pam"][1:] == "GG"
        assert cand["predicted_efficiency"] == pytest.approx(0.7)
        assert cand["predicted_purity"] == pytest.approx(0.55)
        # Window must be 5 nt wide for ABE (positions 4..8 = 5 positions).
        assert cand["window_end"] - cand["window_start"] == 4
    assert "v1_heuristic_substitute" in body["notes"]


def test_registration_present() -> None:
    """Tool registers into REGISTRY with phases={5} and base_editing only."""
    import shared.design_tools  # noqa: F401 -- side-effect: registers stubs
    from shared.tool_registry import REGISTRY

    assert "design_base_edit" in REGISTRY
    spec = REGISTRY["design_base_edit"]
    assert spec.phases == frozenset({5})
    assert spec.strategy_classes == frozenset({"base_editing"})


def test_invalid_edit_position_rejected(client: TestClient) -> None:
    """edit_position > region length must 422."""
    resp = client.post(
        "/tools/design_base_edit",
        json={
            "target_region_sequence": "ACGT" * 8,
            "edit_position": 99,
            "base_editor_chemistry": "ABE",
            "cas_nickase": "SpCas9",
        },
    )
    assert resp.status_code == 422


def test_invalid_base_in_region_rejected(client: TestClient) -> None:
    """Non-ACGT bases (e.g. N) in target_region_sequence are rejected by schema."""
    resp = client.post(
        "/tools/design_base_edit",
        json={
            "target_region_sequence": "NNNNAAAATTTTGGGGCCCCAAAA",
            "edit_position": 5,
            "base_editor_chemistry": "ABE",
            "cas_nickase": "SpCas9",
        },
    )
    # Schema pattern is ACGT-only (allowing lowercase). N rejected.
    assert resp.status_code == 422


def test_bystander_positions_enumerated_for_abe(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Multiple A's inside the editing window produce bystander positions."""
    _install_fake_score(monkeypatch, efficiency=0.5, purity=0.4)
    # 40-nt region: many A's so bystanders are likely; engineered with
    # NGG PAMs so spacer enumeration returns candidates.
    region = "CCCCCCCAAAACAAACCCCCAGGGGGGGCAGGGGGAAATT"
    assert len(region) == 40
    edit_position = 9
    assert region[edit_position - 1] == "A"
    resp = client.post(
        "/tools/design_base_edit",
        json={
            "target_region_sequence": region,
            "edit_position": edit_position,
            "base_editor_chemistry": "ABE",
            "cas_nickase": "SpCas9",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    # At least one candidate should report a non-empty bystander list since
    # the region is A-rich inside the windows.
    assert body["candidates"], (
        f"expected candidates but got none; notes={body['notes']!r}"
    )
    assert any(c["bystander_positions"] for c in body["candidates"])


def test_bystander_positions_enumerated_for_cbe_synthetic(
    client: TestClient,
) -> None:
    """CBE: a synthetic spacer with a known bystander C inside the window
    yields a non-empty bystander_positions list (uses the real heuristic
    scorer end-to-end; no fake score)."""
    # Region designed so the antisense-strand spacer has multiple C's
    # inside the CBE window (3-9) around the edit target.
    #
    # Use the sense strand directly: edit target = C at sense position 10,
    # with neighbor C at position 11 (a bystander when both fall in the
    # window of some spacer). Construct so an NGG PAM follows.
    # Build: position 1-9 = "AAATTAAAT" (no C/G in early window),
    # position 10 = "C" (edit target), 11 = "C" (bystander),
    # 12-19 = "AATTAAAT", 20 = "T", 21 = "T",
    # then enough flanking + a GG PAM so a 20-nt spacer ending in NGG
    # exists with edit at spacer-pos in [3,9].
    #
    # Spacer-start s in [edit-9+1, edit-3+1] = [2, 8].
    # s=8: spacer = region[7..26]; PAM = region[27..29] must end in GG.
    region = "AAATTAAATCCAATTAAATTAAAAAAAAGGAAAAA"
    #         123456789012345678901234567890
    # Position 10='C', 11='C'.
    # Try spacer-start s=8: spacer covers positions 8..27 = "ATCCAATTAAATTAAAAAAA",
    #   PAM at 28..30 = "GGA" (NGG -> ends in GG, good).
    # edit_pos_in_spacer = 10 - 8 + 1 = 3. CBE window is 3-9.
    # spacer[3-1]='C' (edit target). spacer[4-1]='C' (bystander at spacer pos 4).
    assert region[9] == "C"
    assert region[10] == "C"
    resp = client.post(
        "/tools/design_base_edit",
        json={
            "target_region_sequence": region,
            "edit_position": 10,
            "base_editor_chemistry": "CBE",
            "cas_nickase": "SpCas9",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "v1_heuristic_substitute" in body["notes"]
    assert len(body["candidates"]) >= 1
    # At least one forward-strand candidate must report a non-empty
    # bystander list (because the C at sense position 11 sits inside
    # the window of several spacer choices for edit at position 10).
    forward = [c for c in body["candidates"] if c["strand"] == "+"]
    assert any(c["bystander_positions"] for c in forward)


def test_enumerate_bystander_positions_unit() -> None:
    """ABE: a spacer with A at positions 4, 6, 7 and edit at 5 yields [4, 6, 7]."""
    spacer = "CCCAGAACCCCCCCCCCCCC"
    #         12345678901234567890
    bystanders = deepbe_module.enumerate_bystander_positions(spacer, 5, "ABE")
    assert bystanders == [4, 6, 7]


def test_unknown_chemistry_returns_empty_candidates() -> None:
    """If chemistry has no editing window, bystander helper returns []."""
    bystanders = deepbe_module.enumerate_bystander_positions("A" * 20, 5, "UNKNOWN_CHEM")
    assert bystanders == []


# -------- Heuristic scorer rule-value tests ---------------------------------


def test_score_base_edit_known_chemistry_returns_in_range() -> None:
    """ABE8e at the window center with a benign context returns >0
    efficiency and purity == 1.0 (no bystanders in spacer)."""
    # 20-nt spacer with the ONLY A at the window-center position (=6),
    # so there are no bystanders. ABE window center = (4+8)/2 = 6.
    # Build: positions 1-5 = "CCCCC", 6 = "A", 7-20 = "C"*14.
    spacer = "CCCCC" + "A" + "C" * 14
    assert len(spacer) == 20
    assert spacer[5] == "A"  # 1-based position 6 = 'A'
    eff, pur = deepbe_module.score_base_edit(spacer, "ABE8e", 6)
    # ABE8e base scalar = 0.85; flanking flat 0.85; position activity = 1.0.
    # Expected efficiency ~ 0.85 * 1.0 * 0.85 = 0.7225.
    assert eff == pytest.approx(0.85 * 1.0 * 0.85, abs=1e-6)
    assert pur == pytest.approx(1.0)


def test_score_base_edit_cbe_tc_preference() -> None:
    """CBE: TC motif at edit position outranks GC motif at the same
    spacer position (same per-position activity)."""
    # CBE window 3-9, center = 6. Put edit at spacer position 6.
    # Build two spacers identical except for the 5'-flanking base at
    # position 5: "T" (TC preferred) vs "G" (GC disfavored).
    base = "AAAA_CTTTTTTTTTTTTTT"  # underscore = position 5
    spacer_tc = base.replace("_", "T")
    spacer_gc = base.replace("_", "G")
    assert spacer_tc[4] == "T" and spacer_tc[5] == "C"
    assert spacer_gc[4] == "G" and spacer_gc[5] == "C"
    eff_tc, _ = deepbe_module.score_base_edit(spacer_tc, "CBE", 6)
    eff_gc, _ = deepbe_module.score_base_edit(spacer_gc, "CBE", 6)
    assert eff_tc > eff_gc
    # Specifically TC=1.00 vs GC=0.30 -> ratio ~3.33.
    assert eff_tc / eff_gc == pytest.approx(1.00 / 0.30, rel=1e-3)


def test_score_base_edit_rejects_unknown_chemistry() -> None:
    with pytest.raises(ValueError, match="unknown base-editor chemistry"):
        deepbe_module.score_base_edit("A" * 20, "UNKNOWN", 5)


def test_score_base_edit_rejects_bad_spacer_length() -> None:
    with pytest.raises(ValueError, match="spacer must be 20 nt"):
        deepbe_module.score_base_edit("A" * 19, "ABE", 5)


# -------- SCD HBB E6V canary ------------------------------------------------


def test_scd_hbb_e6v_returns_minus_strand_candidate(client: TestClient) -> None:
    """SCD canary: HBB E6V correction requires editing the antisense
    strand because the sickle allele (GAG -> GTG at codon 6) places a
    T on the sense strand at the variant position; ABE on the antisense
    strand sees an A and can revert it.

    The real HBB locus has limited NGG PAM access near codon 6 (one of
    the documented reasons SCD base-editing therapies typically use
    PAM-flexible variants like SpRY or PE-NRCH-NG). This test uses a
    SYNTHETIC region that preserves the sickle motif (CCTGTGGAG, codon
    5 end + sickle codon 6 'GTG' + codon 7 start) but engineers
    NGG-friendly 5' flanking context so the antisense spacer
    enumeration can place a candidate.

    The biologically load-bearing assertion is structural: when the
    user requests an edit at a sense-strand 'T' for ABE chemistry,
    at least one MINUS-strand candidate is returned. That is the
    feature this canary exercises (reverse-strand enumeration —
    Stage-2 punch item #8).
    """
    # Synthetic HBB-like construct: helpful 5' flanking + sickle motif
    # + 3' padding. The 5' flanking is chosen to place an "GG" on the
    # antisense strand 3 nt 3' of the antisense spacer's end.
    sense = (
        "AAAACCTGCCAAAATTTCCC"   # 5' padding, NGG-friendly on antisense
        "AAAAAAAA"                # extra 5' context to push the motif inward
        "CCTGTGGAG"               # codon 5 end + sickle codon 6 GTG + codon 7 G
        "AAAACCAAAAGCC"           # 3' padding
    )
    motif_index = sense.index("CCTGTGGAG")
    # In "CCTGTGGAG", the sickle 'T' (codon 6 middle position) is at
    # offset 4 (C-C-T-G-T-G-G-A-G; positions 0..8).
    sickle_t_pos_zero_based = motif_index + 4
    sickle_t_pos = sickle_t_pos_zero_based + 1  # 1-based
    assert sense[sickle_t_pos_zero_based] == "T"

    resp = client.post(
        "/tools/design_base_edit",
        json={
            "target_region_sequence": sense,
            "edit_position": sickle_t_pos,
            "base_editor_chemistry": "ABE",
            "cas_nickase": "SpCas9",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "v1_heuristic_substitute" in body["notes"]
    minus_strand = [c for c in body["candidates"] if c["strand"] == "-"]
    assert minus_strand, (
        "SCD HBB E6V canary expected at least one minus-strand candidate; "
        f"got candidates={body['candidates']!r}, notes={body['notes']!r}"
    )
    assert all(c["predicted_efficiency"] > 0.0 for c in minus_strand)


# -------- SpCas9-NRCH (NCN PAM) per-nickase dispatcher --------------------


def test_spcas9_nrch_emits_candidates_for_ncn_pam(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SpCas9-NRCH: an `A` at edit_position 35 of a 60-nt region with
    an `NCN` PAM (e.g., 'ACA') downstream of a valid spacer must yield
    >=1 candidate. ABE8e window is positions 4-8; for edit_pos=35,
    spacer-start s in [35-7, 35-3] = [28, 32]; PAM at positions s+20..s+22.
    Plant an NCN PAM at positions 48-50 (s=28) — 'ACA' is N=A, C=C, N=A.
    """
    _install_fake_score(monkeypatch, efficiency=0.6, purity=0.7)
    # Position indexing is 1-based throughout the docstring; build a
    # 60-nt region with:
    #   - position 35 = 'A' (the edit target)
    #   - positions 28..47 = a 20-nt spacer covering edit_pos=35
    #     (edit at spacer offset 35-28+1 = 8, inside ABE window 4-8)
    #   - positions 48..50 = "ACA" (NCN PAM, NOT NGG)
    # Padding everywhere else avoids accidental NGGs that could confuse
    # the assertion.
    region = list("T" * 60)
    region[34] = "A"  # 1-based pos 35
    # Spacer body at 28..47 (positions 28..47 inclusive). Leave most as T;
    # ensure the edit base is A (already set) and the rest are ACGT.
    region[47] = "A"  # 1-based 48
    region[48] = "C"  # 1-based 49
    region[49] = "A"  # 1-based 50
    region_str = "".join(region)
    assert len(region_str) == 60
    assert region_str[34] == "A"
    assert region_str[47:50] == "ACA"

    resp = client.post(
        "/tools/design_base_edit",
        json={
            "target_region_sequence": region_str,
            "edit_position": 35,
            "base_editor_chemistry": "ABE8e",
            "cas_nickase": "SpCas9_NRCH",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["cas_nickase"] == "SpCas9_NRCH"
    assert len(body["candidates"]) >= 1, (
        f"expected >=1 NRCH candidate; got {body['candidates']!r}, "
        f"notes={body['notes']!r}"
    )
    # All returned PAMs must satisfy NCN (position-2 'C').
    for cand in body["candidates"]:
        assert len(cand["pam"]) == 3
        assert cand["pam"][1] == "C", f"non-NCN PAM leaked through: {cand['pam']!r}"


def test_spcas9_ng_emits_candidates_for_ng_pam(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SpCas9-NG: an `A` at edit_position 35 of a 60-nt region with
    an `NG` PAM (specifically NGT or NGA — NOT NGG) downstream of a
    valid spacer must yield >=1 candidate.

    This isolates the NG-only path: a region with no NGG anywhere must
    still produce candidates because SpCas9-NG only requires the second
    PAM base = 'G'.
    """
    _install_fake_score(monkeypatch, efficiency=0.6, purity=0.7)
    region = list("T" * 60)
    region[34] = "A"  # 1-based pos 35
    # PAM at 48..50: 'AGT' is NG (position-2 'G'), NOT NGG.
    region[47] = "A"  # 1-based 48
    region[48] = "G"  # 1-based 49
    region[49] = "T"  # 1-based 50 — explicitly NOT 'G'
    region_str = "".join(region)
    assert len(region_str) == 60
    assert region_str[47:50] == "AGT"

    resp = client.post(
        "/tools/design_base_edit",
        json={
            "target_region_sequence": region_str,
            "edit_position": 35,
            "base_editor_chemistry": "ABE8e",
            "cas_nickase": "SpCas9_NG",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["cas_nickase"] == "SpCas9_NG"
    assert len(body["candidates"]) >= 1
    for cand in body["candidates"]:
        assert len(cand["pam"]) == 3
        assert cand["pam"][1] == "G", f"non-NG PAM leaked through: {cand['pam']!r}"


def test_spcas9_nrch_rejects_ngg_only_region(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SpCas9-NRCH against a region with ONLY NGG PAMs must yield 0
    sense-strand candidates from the PAM dispatcher. The minus-strand
    enumeration will see the reverse-complement of the region (NGG ->
    CCN on the antisense), which also fails NCN at position-2; so total
    candidates remain 0.

    NOTE: this region's edit target is sense-strand 'A' so the ABE
    enumerator only walks the SENSE strand (antisense_reachable is False
    because complement('A') = 'T' != target_base 'A' for ABE).
    """
    _install_fake_score(monkeypatch, efficiency=0.6, purity=0.7)
    # Re-use the happy-path region geometry — it's full of NGG PAMs by
    # construction, and edit_pos=10 places an 'A' for ABE-family.
    region40 = "CCCAAGGGGAAGGGGGGCCCCCAGGGGAGGGCGGGGTTGG"
    assert len(region40) == 40
    assert region40[9] == "A"

    resp = client.post(
        "/tools/design_base_edit",
        json={
            "target_region_sequence": region40,
            "edit_position": 10,
            "base_editor_chemistry": "ABE",
            "cas_nickase": "SpCas9_NRCH",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["candidates"] == [], (
        f"expected 0 NRCH candidates against NGG-only region; "
        f"got {body['candidates']!r}"
    )
    assert "no_spacer_placed_edit_position_in_window" in body["notes"]


def test_spcas9_nrch_hbb_makassar_path(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SpCas9-NRCH + ABE8e against the HBB-Makassar / sickle-allele
    geometry: the sickle 'T' (sense) corresponds to an 'A' on the
    antisense strand; ABE8e on antisense reverts. Construct a synthetic
    60-nt region with:
      - the sickle motif 'CCTGTGGAG' (codon 5 end + GTG + codon 7 start)
        somewhere inside
      - antisense-strand NCN PAM 3' of an antisense spacer that places
        the antisense 'A' inside the ABE8e window (4-8).
    Assert >=1 candidate is returned. This is the original Case A
    regression: with the hardcoded NGG filter, this combination
    returned 0 candidates with note 'no_spacer_placed_edit_position_in_window'.
    """
    _install_fake_score(monkeypatch, efficiency=0.6, purity=0.7)
    # Build the SENSE strand. We want, on the ANTISENSE strand, a
    # 20-nt spacer ending just before an NCN PAM. The 1-based sickle
    # 'T' position will live mid-region (sense). The antisense 'A' for
    # that sickle 'T' is at sense_index. Antisense reads 5'->3' from
    # the right of the sense, so an antisense-strand PAM 3' of an
    # antisense spacer corresponds, on the sense strand, to a motif
    # 5' (left) of the sickle position.
    #
    # Easier: construct sense such that the REVERSE-COMPLEMENT of the
    # region has the layout from `test_spcas9_nrch_emits_candidates_for_ncn_pam`:
    # antisense position 35 = 'A', antisense PAM at 48..50 = 'ACA' (NCN).
    #
    # Build the antisense view directly, then sense = revcomp(antisense).
    antisense = list("T" * 60)
    antisense[34] = "A"  # antisense 1-based pos 35
    antisense[47] = "A"
    antisense[48] = "C"
    antisense[49] = "A"  # NCN PAM at antisense 48-50
    antisense_str = "".join(antisense)
    # sense = revcomp(antisense)
    _COMP = {"A": "T", "T": "A", "C": "G", "G": "C"}
    sense = "".join(_COMP[b] for b in reversed(antisense_str))
    assert len(sense) == 60
    # The antisense 'A' at antisense_pos 35 corresponds to sense position
    # 60 - 35 + 1 = 26.
    assert sense[25] == "T", (
        f"expected sickle-style 'T' on sense at pos 26; got {sense[25]!r}"
    )

    resp = client.post(
        "/tools/design_base_edit",
        json={
            "target_region_sequence": sense,
            "edit_position": 26,
            "base_editor_chemistry": "ABE8e",
            "cas_nickase": "SpCas9_NRCH",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["cas_nickase"] == "SpCas9_NRCH"
    assert len(body["candidates"]) >= 1, (
        f"NRCH HBB-Makassar path expected >=1 candidate; got "
        f"{body['candidates']!r}, notes={body['notes']!r}"
    )
    # At least one candidate should be on the minus strand (the whole
    # point of NRCH unlock for the HBB-Makassar geometry).
    minus_strand = [c for c in body["candidates"] if c["strand"] == "-"]
    assert minus_strand, (
        f"HBB-Makassar path expected a minus-strand NRCH candidate; "
        f"got candidates={body['candidates']!r}"
    )
    for cand in body["candidates"]:
        assert cand["pam"][1] == "C", f"non-NCN PAM leaked: {cand['pam']!r}"
