"""SSE streaming endpoint test with the OpenAI SDK mocked."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app import app


class _FakeStream:
    def __init__(self, chunks):
        self._chunks = chunks

    def __aiter__(self):
        async def _gen():
            for c in self._chunks:
                yield c

        return _gen()


def _make_chunk(content=None, usage=None):
    delta = SimpleNamespace(
        content=content, reasoning_content=None, model_extra={}
    )
    choices = [SimpleNamespace(delta=delta)] if content else []

    usage_obj = None
    if usage is not None:
        usage_obj = SimpleNamespace(
            prompt_tokens=usage["prompt_tokens"],
            completion_tokens=usage["completion_tokens"],
            total_tokens=usage["prompt_tokens"] + usage["completion_tokens"],
            prompt_tokens_details=SimpleNamespace(cached_tokens=0),
            completion_tokens_details=SimpleNamespace(reasoning_tokens=0),
        )
    return SimpleNamespace(choices=choices, usage=usage_obj)


def test_sse_stream_emits_data_frames_and_done() -> None:
    chunks = [
        _make_chunk(content="hello "),
        _make_chunk(content="world"),
        _make_chunk(usage={"prompt_tokens": 4, "completion_tokens": 2}),
    ]
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=AsyncMock(return_value=_FakeStream(chunks)))
        )
    )
    payload = {"messages": [{"role": "user", "content": "hi"}]}
    with patch("service.get_async_client", return_value=fake_client):
        with TestClient(app) as client:
            with client.stream(
                "POST", "/v1/chat/completions/stream", json=payload
            ) as resp:
                assert resp.status_code == 200
                assert resp.headers["content-type"].startswith("text/event-stream")
                body = b"".join(resp.iter_bytes()).decode("utf-8")

    frames = [
        line[len("data: "):]
        for line in body.splitlines()
        if line.startswith("data: ")
    ]
    assert frames[-1] == "[DONE]"
    # All non-[DONE] frames must be valid JSON.
    parsed = [json.loads(f) for f in frames[:-1]]
    contents = [p["content"] for p in parsed if p.get("content")]
    assert "".join(contents) == "hello world"
    assert any(p.get("usage") for p in parsed)
