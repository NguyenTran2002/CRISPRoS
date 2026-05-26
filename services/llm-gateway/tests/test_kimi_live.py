"""Live round-trip tests against the real Fireworks AI Kimi K2.6 endpoint.

Marked `@pytest.mark.slow` so they're excluded from the default test run.
Skipped when FIREWORKS_API_KEY is unset.

Three scenarios exercised end-to-end:
  1. text-only chat completion
  2. image input (8×8 red PNG)
  3. PDF input (single-page generated in-test)
"""

from __future__ import annotations

import base64
import io
import os

import pytest
from PIL import Image

pytest.importorskip("openai")

from schemas import Attachment, ChatMessage, ChatRequest  # noqa: E402
from service import complete_chat  # noqa: E402

pytestmark = pytest.mark.slow

requires_key = pytest.mark.skipif(
    not os.environ.get("FIREWORKS_API_KEY"),
    reason="FIREWORKS_API_KEY not set",
)


def _tiny_png_b64() -> str:
    img = Image.new("RGB", (8, 8), "red")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _tiny_pdf_b64() -> str:
    img = Image.new("RGB", (200, 260), "white")
    buf = io.BytesIO()
    img.save(buf, "PDF")
    return base64.b64encode(buf.getvalue()).decode("ascii")


@requires_key
@pytest.mark.asyncio
async def test_live_text_roundtrip() -> None:
    req = ChatRequest(
        messages=[ChatMessage(role="user", content="Reply with exactly: pong")],
        system="You are a terse assistant.",
        reasoning_enabled=False,
        max_tokens=64,
    )
    resp = await complete_chat(req)
    assert resp.content.strip() != ""
    assert resp.usage.prompt_tokens > 0
    assert resp.usage.completion_tokens > 0
    assert resp.usage.cost_usd > 0
    assert resp.model == "moonshotai/kimi-k2.6"


@requires_key
@pytest.mark.asyncio
async def test_live_image_roundtrip() -> None:
    att = Attachment(
        kind="image",
        media_type="image/png",
        filename="red.png",
        data_b64=_tiny_png_b64(),
    )
    req = ChatRequest(
        messages=[
            ChatMessage(
                role="user",
                content="What dominant color is in this image? Answer in one word.",
                attachments=[att],
            )
        ],
        reasoning_enabled=False,
        max_tokens=64,
    )
    resp = await complete_chat(req)
    assert resp.content.strip() != ""
    # Kimi K2.6 should reliably identify pure red — but we don't make the
    # test brittle on phrasing. Just confirm the call completed end to end.
    assert resp.usage.prompt_tokens > 0
    assert resp.usage.cost_usd > 0


@requires_key
@pytest.mark.asyncio
async def test_live_pdf_roundtrip() -> None:
    att = Attachment(
        kind="pdf",
        media_type="application/pdf",
        filename="blank.pdf",
        data_b64=_tiny_pdf_b64(),
    )
    req = ChatRequest(
        messages=[
            ChatMessage(
                role="user",
                content="How many pages are in this PDF? Answer with just the number.",
                attachments=[att],
            )
        ],
        reasoning_enabled=False,
        max_tokens=64,
    )
    resp = await complete_chat(req)
    assert resp.content.strip() != ""
    assert resp.usage.prompt_tokens > 0
    assert resp.usage.cost_usd > 0
