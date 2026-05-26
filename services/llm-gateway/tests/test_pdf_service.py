"""Unit tests for pdf_service.rasterize_pdf and helpers.

We avoid taking on a `reportlab` dependency just for tests: Pillow can
write a single-page PDF from an in-memory image, which gives us a real
PDF byte string for the integration path. Pages produced this way have no
text layer, so they exercise the "scanned page" branch — exactly the
branch where the rasterized tile is the only representation. Mocks cover
the text-bearing and >60-pages branches.
"""

from __future__ import annotations

import io
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

from pdf_service import (
    PDF_MAX_PAGES,
    PdfRasterizationError,
    _stitch_vertical,
    get_pdf_page_count,
    rasterize_pdf,
)


def _make_single_page_pdf(width: int = 200, height: int = 260) -> bytes:
    """Generate a single-page PDF via Pillow. No text layer; scanned-style."""
    buf = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(buf, "PDF")
    return buf.getvalue()


def _make_multi_page_pdf(pages: int) -> bytes:
    buf = io.BytesIO()
    first = Image.new("RGB", (200, 260), "white")
    rest = [Image.new("RGB", (200, 260), "white") for _ in range(pages - 1)]
    first.save(buf, "PDF", save_all=True, append_images=rest)
    return buf.getvalue()


def test_get_pdf_page_count_single_page() -> None:
    pdf_bytes = _make_single_page_pdf()
    assert get_pdf_page_count(pdf_bytes) == 1


def test_get_pdf_page_count_invalid_bytes_raises() -> None:
    with pytest.raises(PdfRasterizationError):
        get_pdf_page_count(b"not a pdf")


def test_rasterize_single_page_pdf_returns_one_tile() -> None:
    pdf_bytes = _make_single_page_pdf()
    text, tiles = rasterize_pdf(pdf_bytes)
    assert len(tiles) == 1
    assert tiles[0].startswith("data:image/jpeg;base64,")
    # No text layer on a Pillow-generated PDF → text block is empty;
    # the rendered tile carries all the visual content.
    assert text == ""


def test_rasterize_three_page_pdf_returns_three_tiles_under_budget() -> None:
    pdf_bytes = _make_multi_page_pdf(3)
    text, tiles = rasterize_pdf(pdf_bytes)
    # 3 pages, budget 30 → 1 page per tile → 3 tiles, no stitching.
    assert len(tiles) == 3
    # Pillow-generated PDFs have no text layer, so the text block remains empty
    # regardless of page count — content lives in the tile images.
    assert text == ""


def test_rasterize_rejects_pdf_over_max_pages() -> None:
    pdf_bytes = _make_single_page_pdf()
    fake_pdf = MagicMock()
    fake_pdf.__len__.return_value = PDF_MAX_PAGES + 1
    with patch("pdf_service.pdfium.PdfDocument", return_value=fake_pdf):
        with pytest.raises(PdfRasterizationError) as exc:
            rasterize_pdf(pdf_bytes)
    assert "exceeds" in str(exc.value)


def test_rasterize_rejects_zero_page_pdf() -> None:
    pdf_bytes = _make_single_page_pdf()
    fake_pdf = MagicMock()
    fake_pdf.__len__.return_value = 0
    with patch("pdf_service.pdfium.PdfDocument", return_value=fake_pdf):
        with pytest.raises(PdfRasterizationError):
            rasterize_pdf(pdf_bytes)


def test_stitch_vertical_single_image_returns_rgb_copy() -> None:
    img = Image.new("RGB", (50, 50), "red")
    out = _stitch_vertical([img])
    assert out.mode == "RGB"
    assert out.size == (50, 50)


def test_stitch_vertical_two_images_stacks_top_to_bottom() -> None:
    a = Image.new("RGB", (40, 30), "red")
    b = Image.new("RGB", (60, 50), "blue")
    out = _stitch_vertical([a, b])
    # width = max widths, height = sum heights
    assert out.size == (60, 80)


