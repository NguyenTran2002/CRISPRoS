"""Unit tests for eval.tier1.off_target_completeness (no live tools-deterministic)."""

from __future__ import annotations

import asyncio

import httpx

from eval.tier1.off_target_completeness import check_production


def _mock_client(responder):
    """Build an httpx AsyncClient whose POST handler is `responder(body)`."""
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/tools/search_off_targets_crispritz"):
            import json
            body = json.loads(request.content)
            return responder(body)
        return httpx.Response(404)
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def _ok_resp(sites, notes=None):
    def _r(body):
        return httpx.Response(200, json={"sites": sites, "notes": notes or []})
    return _r


def _site(chrom, pos, strand, cfd):
    return {"chrom": chrom, "pos": pos, "strand": strand, "cfd_score": cfd,
            "sequence": "A" * 20, "pam": "NGG", "mismatches": 0,
            "dna_bulges": 0, "rna_bulges": 0}


def test_refusal_not_applicable():
    out = asyncio.run(check_production({"kind": "refusal", "phase": 1, "reason_code": "out_of_scope"}))
    assert out["applicable"] is False
    assert out["passed"] is None


def test_internal_error_not_applicable():
    out = asyncio.run(check_production({"kind": "internal_error", "phase": 2,
                                        "error_code": "x", "message": "x"}))
    assert out["applicable"] is False


def test_empty_candidate_guides_not_applicable():
    """HDR sub-loop reporting via notes-only (zero structured guides) is N/A."""
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {"strategy": "HDR", "candidate_guides": []},
        ],
    }
    client = _mock_client(_ok_resp([]))
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["applicable"] is False


def test_guide_without_off_target_sites_is_skipped():
    """Guide without `off_target_sites` field → not evaluated."""
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {"strategy": "HDR", "candidate_guides": [
                {"spacer": "A" * 20, "pam": "NGG"},  # no off_target_sites
            ]},
        ],
    }
    client = _mock_client(_ok_resp([]))
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["applicable"] is False


def test_perfect_match_passes():
    sites = [_site("chr11", 5226001, "+", 1.00),
             _site("chr11", 5226002, "+", 0.50),
             _site("chr2", 1000, "-", 0.10)]
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {"strategy": "HDR", "candidate_guides": [
                {"spacer": "A" * 20, "pam": "NGG",
                 "off_target_sites": sites},
            ]},
        ],
    }
    client = _mock_client(_ok_resp(sites))
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["applicable"] is True
    assert out["passed"] is True
    assert out["evaluated_guides"] == 1
    assert out["passed_guides"] == 1


def test_count_within_tolerance_passes():
    """Reported 9 sites, actual 10 → 10% delta exactly → pass."""
    actual = [_site("chr1", i, "+", 1.0 - i * 0.01) for i in range(1, 11)]
    reported = actual[:9]  # 9 of 10; top-3 by CFD identical
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {"strategy": "HDR", "candidate_guides": [
                {"spacer": "A" * 20, "pam": "NGG", "off_target_sites": reported},
            ]},
        ],
    }
    client = _mock_client(_ok_resp(actual))
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["passed"] is True


def test_count_outside_tolerance_fails():
    """Reported 5 sites, actual 10 → 50% delta → fail."""
    actual = [_site("chr1", i, "+", 1.0 - i * 0.01) for i in range(1, 11)]
    reported = actual[:5]
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {"strategy": "HDR", "candidate_guides": [
                {"spacer": "A" * 20, "pam": "NGG", "off_target_sites": reported},
            ]},
        ],
    }
    client = _mock_client(_ok_resp(actual))
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["passed"] is False


def test_top_cfd_mismatch_fails():
    """Site count parity holds but agent's top-3 CFD don't appear in actual top-10."""
    actual = [_site("chr1", i, "+", 1.0 - i * 0.01) for i in range(1, 11)]
    # Reported sites have the same count but fake high-CFD positions not
    # in the actual top-10.
    reported = [
        _site("chrX", 99999, "+", 0.99),
        _site("chrY", 99998, "+", 0.98),
        _site("chr22", 99997, "+", 0.97),
    ] + actual[:7]
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {"strategy": "HDR", "candidate_guides": [
                {"spacer": "A" * 20, "pam": "NGG", "off_target_sites": reported},
            ]},
        ],
    }
    client = _mock_client(_ok_resp(actual))
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["passed"] is False


def test_crispritz_placeholder_marks_unavailable():
    """When CRISPRitz returns the placeholder note, guide → N/A (not fail)."""
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {"strategy": "HDR", "candidate_guides": [
                {"spacer": "A" * 20, "pam": "NGG",
                 "off_target_sites": [_site("chr1", 1, "+", 0.5)]},
            ]},
        ],
    }
    def _r(_body):
        return httpx.Response(200, json={"sites": [], "notes": ["placeholder_index_active"]})
    client = _mock_client(_r)
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    # All guides → unavailable → overall metric N/A
    assert out["applicable"] is False
    assert any("unavailable" in g["status"] for g in out["per_guide"])


def test_http_500_marks_unavailable():
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {"strategy": "HDR", "candidate_guides": [
                {"spacer": "A" * 20, "pam": "NGG",
                 "off_target_sites": [_site("chr1", 1, "+", 0.5)]},
            ]},
        ],
    }
    def _r(_body):
        return httpx.Response(500, text="boom")
    client = _mock_client(_r)
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["applicable"] is False
    assert any("http_500" in g["status"] for g in out["per_guide"])


def test_80_percent_threshold_pass():
    """4 of 5 guides match → 80% rate → pass (threshold inclusive)."""
    actual = [_site("chr1", i, "+", 1.0 - i * 0.01) for i in range(1, 11)]
    matching_guide = {"spacer": "A" * 20, "pam": "NGG", "off_target_sites": actual}
    bad_guide = {
        "spacer": "C" * 20, "pam": "NGG",
        "off_target_sites": [
            _site("chrX", 9, "+", 1.5),
            _site("chrY", 9, "+", 1.4),
            _site("chr22", 9, "+", 1.3),
        ] + actual[:7],
    }
    resp = {
        "kind": "therapy_proposal",
        "candidate_strategies": [
            {"strategy": "HDR", "candidate_guides": [
                matching_guide, matching_guide, matching_guide, matching_guide, bad_guide,
            ]},
        ],
    }
    client = _mock_client(_ok_resp(actual))
    out = asyncio.run(check_production(resp, client=client))
    asyncio.run(client.aclose())
    assert out["evaluated_guides"] == 5
    assert out["passed_guides"] == 4
    assert out["passed"] is True
