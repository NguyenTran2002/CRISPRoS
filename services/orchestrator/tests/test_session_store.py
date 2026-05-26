"""Unit tests for the in-memory chat session store."""

from __future__ import annotations

import pytest

from shared.llm_client import GatewayMessage

from session_store import SessionStore, get_session_store, reset_session_store_for_tests


@pytest.mark.asyncio
async def test_empty_session_returns_empty_history() -> None:
    store = SessionStore()
    history = await store.load_history("sess-new")
    assert history == []


@pytest.mark.asyncio
async def test_load_save_round_trips_messages() -> None:
    store = SessionStore()
    msgs = [
        GatewayMessage(role="user", content="hi"),
        GatewayMessage(role="assistant", content="hello"),
    ]
    await store.save_history("sess-a", msgs)
    loaded = await store.load_history("sess-a")
    assert [m.content for m in loaded] == ["hi", "hello"]


@pytest.mark.asyncio
async def test_load_returns_copy_not_alias() -> None:
    store = SessionStore()
    msgs = [GatewayMessage(role="user", content="hi")]
    await store.save_history("sess-a", msgs)
    loaded1 = await store.load_history("sess-a")
    loaded1.append(GatewayMessage(role="user", content="MUTATED"))
    loaded2 = await store.load_history("sess-a")
    assert len(loaded2) == 1
    assert loaded2[0].content == "hi"


@pytest.mark.asyncio
async def test_history_caps_at_max_history() -> None:
    store = SessionStore(max_history=5)
    msgs = [GatewayMessage(role="user", content=f"msg{i}") for i in range(20)]
    await store.save_history("sess-cap", msgs)
    loaded = await store.load_history("sess-cap")
    assert len(loaded) == 5
    # Tail-trim keeps the most recent (so msg15..msg19).
    assert loaded[0].content == "msg15"
    assert loaded[-1].content == "msg19"


@pytest.mark.asyncio
async def test_cache_and_get_proposal_round_trip() -> None:
    store = SessionStore()
    proposal = {"kind": "therapy_proposal", "candidate_strategies": []}
    await store.cache_proposal("sess-x", proposal)
    got = await store.get_proposal("sess-x")
    assert got == proposal


@pytest.mark.asyncio
async def test_get_proposal_missing_returns_none() -> None:
    store = SessionStore()
    assert await store.get_proposal("sess-nope") is None


@pytest.mark.asyncio
async def test_clear_drops_both_history_and_proposal() -> None:
    store = SessionStore()
    await store.save_history(
        "sess-clr", [GatewayMessage(role="user", content="hi")]
    )
    await store.cache_proposal("sess-clr", {"kind": "refusal"})
    await store.clear("sess-clr")
    assert await store.load_history("sess-clr") == []
    assert await store.get_proposal("sess-clr") is None


def test_new_session_id_format() -> None:
    sid = SessionStore.new_session_id()
    assert sid.startswith("sess-")
    assert len(sid) == len("sess-") + 12


def test_module_singleton_is_idempotent() -> None:
    reset_session_store_for_tests()
    a = get_session_store()
    b = get_session_store()
    assert a is b
    reset_session_store_for_tests()
    c = get_session_store()
    assert c is not a
