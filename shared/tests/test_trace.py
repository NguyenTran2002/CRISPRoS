"""Unit tests for shared/trace.py — record/replay infrastructure.

Covers:
- match_key canonicalization + stability
- Recorder writes events.jsonl + manifest.json in the documented shape
- Replayer round-trip + cursor advancement
- ReplayMismatchError on unknown call
- Forward-search skip with warning when the agent diverges
- validate_env raises on dual-set; allows single-set / neither-set
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from shared.llm_client import (
    GatewayMessage,
    GatewayResponse,
    GatewayUsage,
)
from shared.trace import (
    ENV_RECORD_DIR,
    ENV_REPLAY_FROM,
    SCHEMA_VERSION,
    Recorder,
    Replayer,
    ReplayMismatchError,
    llm_request_dict,
    match_key,
    tool_request_dict,
    validate_env,
)


# ---------------------------------------------------------------------------
# match_key
# ---------------------------------------------------------------------------


def test_match_key_is_stable_across_key_order() -> None:
    req_a = {"x": 1, "y": [{"a": "1", "b": "2"}], "z": None}
    req_b = {"z": None, "y": [{"b": "2", "a": "1"}], "x": 1}
    assert match_key("llm_call", req_a) == match_key("llm_call", req_b)


def test_match_key_differs_by_event_type() -> None:
    req = {"foo": "bar"}
    assert match_key("llm_call", req) != match_key("tool_call", req)


def test_match_key_differs_on_value_change() -> None:
    a = match_key("tool_call", {"tool_name": "x", "arguments_json": '{"a":1}'})
    b = match_key("tool_call", {"tool_name": "x", "arguments_json": '{"a":2}'})
    assert a != b


# ---------------------------------------------------------------------------
# Recorder
# ---------------------------------------------------------------------------


def _make_response(content: str = "ok") -> GatewayResponse:
    return GatewayResponse(
        model="kimi-k2p6",
        content=content,
        reasoning_content="",
        usage=GatewayUsage(
            prompt_tokens=10,
            completion_tokens=5,
            total_tokens=15,
            cost_usd=0.0001,
        ),
        tool_calls=None,
    )


def _make_tool_msg(tool_call_id: str = "call_1", payload: str = '{"ok":true}') -> GatewayMessage:
    return GatewayMessage(role="tool", tool_call_id=tool_call_id, content=payload)


def _llm_req(seed: int) -> dict:
    return llm_request_dict(
        messages=[GatewayMessage(role="user", content=f"hello-{seed}")],
        system=None,
        tools=None,
        tool_choice=None,
        temperature=1.0,
        top_p=0.95,
        max_tokens=16384,
        response_format=None,
        conversation_id=None,
        reasoning_enabled=True,
    )


def _tool_req(name: str, args: str) -> dict:
    return tool_request_dict(tool_name=name, arguments_json=args)


def test_recorder_writes_events_and_manifest(tmp_path: Path) -> None:
    rec = Recorder(tmp_path, query="design CRISPR therapy")
    # 3 LLM + 2 tool events
    for i in range(3):
        rec.record_llm(
            request=_llm_req(i),
            response=_make_response(f"r{i}"),
            phase=1 + i,
            iteration=1,
            started_at_utc="2026-05-25T00:00:00.000Z",
            duration_ms=12.5,
        )
    for j, name in enumerate(("lookup_gene", "lookup_variant")):
        rec.record_tool(
            request=_tool_req(name, '{"q":"HBB"}'),
            response=_make_tool_msg(f"call_{j}"),
            phase=2,
            iteration=1,
            started_at_utc="2026-05-25T00:00:01.000Z",
            duration_ms=4.0,
        )
    rec.finalize(final_response={"kind": "therapy_proposal"})

    # Session dir exists
    assert rec.session_dir.exists()
    assert rec.events_path.exists()
    assert rec.manifest_path.exists()

    # events.jsonl — one JSON per line, indices 0..4
    lines = rec.events_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 5
    events = [json.loads(line) for line in lines]
    assert [e["event_idx"] for e in events] == [0, 1, 2, 3, 4]
    assert events[0]["event_type"] == "llm_call"
    assert events[3]["event_type"] == "tool_call"
    for ev in events:
        assert "match_key" in ev
        assert "started_at_utc" in ev
        assert "duration_ms" in ev
        assert "request" in ev and "response" in ev

    # manifest.json shape
    manifest = json.loads(rec.manifest_path.read_text(encoding="utf-8"))
    assert manifest["session_id"].startswith("sess-")
    assert manifest["query"] == "design CRISPR therapy"
    assert manifest["final_response"] == {"kind": "therapy_proposal"}
    assert manifest["event_count"] == 5
    assert manifest["schema_version"] == SCHEMA_VERSION


def test_recorder_session_dir_is_unique(tmp_path: Path) -> None:
    r1 = Recorder(tmp_path, query="q1")
    r2 = Recorder(tmp_path, query="q2")
    assert r1.session_dir != r2.session_dir


# ---------------------------------------------------------------------------
# Replayer — round-trip
# ---------------------------------------------------------------------------


def test_replayer_round_trip(tmp_path: Path) -> None:
    rec = Recorder(tmp_path, query="hello")
    requests_responses_llm = []
    for i in range(3):
        req = _llm_req(i)
        resp = _make_response(f"r{i}")
        rec.record_llm(
            request=req,
            response=resp,
            phase=i + 1,
            iteration=1,
            started_at_utc="2026-05-25T00:00:00.000Z",
            duration_ms=1.0,
        )
        requests_responses_llm.append((req, resp))
    requests_responses_tool = []
    for j, name in enumerate(("a", "b")):
        req = _tool_req(name, f'{{"j":{j}}}')
        resp = _make_tool_msg(f"c_{j}", f'{{"j":{j}}}')
        rec.record_tool(
            request=req,
            response=resp,
            phase=2,
            iteration=1,
            started_at_utc="2026-05-25T00:00:01.000Z",
            duration_ms=2.0,
        )
        requests_responses_tool.append((req, resp))
    rec.finalize(final_response={"kind": "therapy_proposal"})

    rep = Replayer(rec.session_dir)
    for req, resp in requests_responses_llm:
        cached = rep.consume(event_type="llm_call", request=req)
        assert cached == resp.model_dump(mode="json")
    for req, resp in requests_responses_tool:
        cached = rep.consume(event_type="tool_call", request=req)
        assert cached == resp.model_dump(mode="json")


def test_replayer_mismatch_raises(tmp_path: Path) -> None:
    rec = Recorder(tmp_path, query="x")
    rec.record_llm(
        request=_llm_req(0),
        response=_make_response("ok"),
        phase=1,
        iteration=1,
        started_at_utc="2026-05-25T00:00:00.000Z",
        duration_ms=1.0,
    )
    rec.finalize(final_response={"kind": "therapy_proposal"})

    rep = Replayer(rec.session_dir)
    with pytest.raises(ReplayMismatchError) as exc:
        rep.consume(event_type="llm_call", request=_llm_req(999))
    assert exc.value.event_type == "llm_call"
    assert exc.value.total_events == 1


def test_replayer_forward_search_skips_divergence(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Agent diverged: recording has [A, B, C] but agent re-issues [A, C] —
    the second call lands on B (no match) so the replayer scans forward
    and matches C, emitting a structured warning.
    """
    import logging

    rec = Recorder(tmp_path, query="div")
    req_a = _llm_req(1)
    req_b = _llm_req(2)
    req_c = _llm_req(3)
    rec.record_llm(
        request=req_a,
        response=_make_response("A"),
        phase=1, iteration=1,
        started_at_utc="t", duration_ms=1.0,
    )
    rec.record_llm(
        request=req_b,
        response=_make_response("B"),
        phase=1, iteration=2,
        started_at_utc="t", duration_ms=1.0,
    )
    rec.record_llm(
        request=req_c,
        response=_make_response("C"),
        phase=1, iteration=3,
        started_at_utc="t", duration_ms=1.0,
    )
    rec.finalize(final_response={"kind": "therapy_proposal"})

    rep = Replayer(rec.session_dir)
    # A matches at cursor
    cached_a = rep.consume(event_type="llm_call", request=req_a)
    assert cached_a["content"] == "A"
    # Skip B: replayer should forward-search and land on C.
    with caplog.at_level(logging.WARNING, logger="shared.trace"):
        cached_c = rep.consume(event_type="llm_call", request=req_c)
    assert cached_c["content"] == "C"


def test_replayer_missing_events_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Replayer(tmp_path / "does-not-exist")


# ---------------------------------------------------------------------------
# Env validation
# ---------------------------------------------------------------------------


def test_validate_env_rejects_both(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_RECORD_DIR, "/tmp/r")
    monkeypatch.setenv(ENV_REPLAY_FROM, "/tmp/s")
    with pytest.raises(RuntimeError, match="Cannot set both"):
        validate_env()


def test_validate_env_allows_either_or_neither(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(ENV_RECORD_DIR, raising=False)
    monkeypatch.delenv(ENV_REPLAY_FROM, raising=False)
    validate_env()  # neither set
    monkeypatch.setenv(ENV_RECORD_DIR, "/tmp/r")
    validate_env()  # record only
    monkeypatch.delenv(ENV_RECORD_DIR, raising=False)
    monkeypatch.setenv(ENV_REPLAY_FROM, "/tmp/s")
    validate_env()  # replay only
