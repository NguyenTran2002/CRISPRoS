"""Unit tests for the OpenAI multimodal content-array builder."""

from __future__ import annotations

import base64
from unittest.mock import patch

import pytest

from multimodal import MultimodalBuildError, build_multimodal_content
from schemas import Attachment


def test_image_attachment_becomes_image_url_part() -> None:
    raw = b"fake-png-bytes"
    att = Attachment(
        kind="image",
        media_type="image/png",
        filename="cat.png",
        data_b64=base64.b64encode(raw).decode("ascii"),
    )
    content = build_multimodal_content("hi", [att])
    assert len(content) == 2  # image_url then text
    image_part, text_part = content
    assert image_part["type"] == "image_url"
    assert image_part["image_url"]["url"].startswith("data:image/png;base64,")
    assert text_part == {"type": "text", "text": "hi"}


def test_pdf_attachment_emits_tiles_and_prepends_text_block() -> None:
    att = Attachment(
        kind="pdf",
        media_type="application/pdf",
        filename="paper.pdf",
        data_b64=base64.b64encode(b"%PDF-fake").decode("ascii"),
    )
    fake_text = "hello body text from page 1\n\nmore body from page 2"
    fake_tiles = ["data:image/jpeg;base64,AAAA", "data:image/jpeg;base64,BBBB"]
    with patch("multimodal.rasterize_pdf", return_value=(fake_text, fake_tiles)):
        content = build_multimodal_content("question?", [att])
    # 2 tile image_url parts + 1 final text part.
    assert len(content) == 3
    assert content[0]["type"] == "image_url"
    assert content[0]["image_url"]["url"] == fake_tiles[0]
    assert content[1]["image_url"]["url"] == fake_tiles[1]
    final_text = content[2]["text"]
    assert '<pdf_attachment filename="paper.pdf">' in final_text
    assert fake_text in final_text
    assert final_text.endswith("question?")


def test_text_file_attachment_prepends_file_block_only() -> None:
    payload = b"x = 1\ny = 2\n"
    att = Attachment(
        kind="text_file",
        media_type="text/x-python",
        filename="snippet.py",
        data_b64=base64.b64encode(payload).decode("ascii"),
    )
    content = build_multimodal_content("explain", [att])
    # No image_url parts; just the text part with the file block prepended.
    assert len(content) == 1
    text = content[0]["text"]
    assert '<file filename="snippet.py">' in text
    assert "x = 1" in text
    assert text.endswith("explain")


def test_pdf_rasterization_failure_raises_multimodal_build_error() -> None:
    att = Attachment(
        kind="pdf",
        media_type="application/pdf",
        filename="broken.pdf",
        data_b64=base64.b64encode(b"oops").decode("ascii"),
    )
    from pdf_service import PdfRasterizationError

    with patch(
        "multimodal.rasterize_pdf", side_effect=PdfRasterizationError("bad pdf")
    ):
        with pytest.raises(MultimodalBuildError, match="bad pdf"):
            build_multimodal_content("q", [att])
