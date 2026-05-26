"""PDF rasterization for vision models without native file upload.

When a conversation runs against a model with `supports_file_via_extraction=True`
(currently only Kimi K2.6 on Fireworks), PDF attachments are converted to a mix
of extracted text and rasterized page images, decided per page:

  - Page has a usable text layer (≥ MIN_PAGE_TEXT_CHARS non-whitespace chars):
    include the extracted text in the inline text block AND render the page to
    a JPEG (matching frontier provider behavior — text catches exact wording,
    image catches figures, layout, tables).
  - Page is scanned / image-of-text: render to JPEG only; no text in the inline
    block (visual OCR is the only available representation).

Vertical stitching combats Fireworks' hard 30-image-per-request cap: for PDFs
above 30 pages, consecutive pages are stacked top-to-bottom into single tile
images so the total image_url part count stays at or under
PDF_PAGES_PER_TILE_BUDGET.

The text block has no per-page markers — page boundaries and identification
are left entirely to the rendered images (printed page numbers, journal
headers/footers, figure captions). The model reads the images to anchor any
page-specific reasoning; the text block is a plain concatenation of
text-bearing pages.

Limits (raises PdfRasterizationError):
  - Total pages: PDF_MAX_PAGES (60)
"""

import base64
import io
import logging
import math

import pypdfium2 as pdfium
from PIL import Image

logger = logging.getLogger(__name__)

# Hard upper bound on total pages. Chose 60 because at our render settings
# (scale=1.0, q=70) the 30-tile request can comfortably fit under the 10 MB
# base64 budget with `pages_per_tile = 2` (60 / 30 = 2). Higher caps would
# require lower quality settings; preferred to keep one coherent quality bar.
PDF_MAX_PAGES = 60

# Fireworks AI hard limit: 30 image_url parts per request. We tile pages to
# stay at or under this — at PDF_MAX_PAGES=60, this means at most 2 pages
# per tile in the worst case.
PDF_PAGES_PER_TILE_BUDGET = 30

# Minimum non-whitespace text-layer characters for a page to be treated as
# text-bearing. Below this, the page is assumed scanned and the text block
# excludes its (likely-garbled) extracted text — the rendered image carries
# all the content. 50 chars is well above caption-fragment noise that
# pypdfium2 occasionally salvages from image-of-text pages.
MIN_PAGE_TEXT_CHARS = 50

# Render scale: 1.0 = 72 DPI (each PDF point becomes one pixel). Empirically
# K2.6 reads body text reliably at this scale even when 4 pages are stitched
# into one tile (probed at JPEG quality down to 40). The lower scale keeps
# per-tile bytes small enough to fit 30 tiles inside the 10 MB base64 cap.
PDF_RENDER_SCALE = 1.0

# JPEG quality. Probed across 85 → 40 with no readability regression; 70 is
# the chosen production setting (clean reading, ~205 KB per 2-page tile).
PDF_JPEG_QUALITY = 70


class PdfRasterizationError(Exception):
    """Raised when a PDF cannot be processed for vision input."""


def get_pdf_page_count(pdf_bytes: bytes) -> int:
    """Return the page count of a PDF byte string."""
    try:
        pdf = pdfium.PdfDocument(pdf_bytes)
        return len(pdf)
    except Exception as e:
        raise PdfRasterizationError(f"Failed to open PDF: {e}") from e


def _stitch_vertical(images: list[Image.Image]) -> Image.Image:
    """Stack PIL images top-to-bottom on a white canvas. Width = max input width."""
    if len(images) == 1:
        return images[0].convert("RGB")
    widths = [img.width for img in images]
    heights = [img.height for img in images]
    tile_w = max(widths)
    tile_h = sum(heights)
    tile = Image.new("RGB", (tile_w, tile_h), "white")
    y = 0
    for img in images:
        x = (tile_w - img.width) // 2  # center if widths differ (rare)
        tile.paste(img.convert("RGB"), (x, y))
        y += img.height
    return tile


def _encode_jpeg_data_url(img: Image.Image) -> tuple[str, int]:
    """JPEG-encode and return (data:image/jpeg;base64,..., raw_byte_count)."""
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=PDF_JPEG_QUALITY, optimize=True)
    raw = buf.getvalue()
    return f"data:image/jpeg;base64,{base64.b64encode(raw).decode('ascii')}", len(raw)


def rasterize_pdf(
    pdf_bytes: bytes,
    *,
    max_pages: int = PDF_MAX_PAGES,
    pages_per_tile_budget: int = PDF_PAGES_PER_TILE_BUDGET,
) -> tuple[str, list[str]]:
    """Extract per-page text, render per-page images, and vertically stitch
    them into tiles that fit within `pages_per_tile_budget`.

    Returns:
        (text_block, tile_data_urls)
        - text_block: concatenated text from text-bearing pages, separated by
          blank lines. No page numbers or position markers — the model reads
          the rendered images for page identification.
        - tile_data_urls: list of `data:image/jpeg;base64,...` strings, one
          per tile (NOT one per page). Length ≤ pages_per_tile_budget.

    Raises:
        PdfRasterizationError if the PDF exceeds `max_pages` or fails to render.
    """
    try:
        pdf = pdfium.PdfDocument(pdf_bytes)
    except Exception as e:
        raise PdfRasterizationError(f"Failed to open PDF: {e}") from e

    page_count = len(pdf)
    if page_count == 0:
        raise PdfRasterizationError("PDF has no pages")
    if page_count > max_pages:
        raise PdfRasterizationError(
            f"PDF has {page_count} pages, exceeds {max_pages}-page limit for this model"
        )

    pages_per_tile = max(1, math.ceil(page_count / pages_per_tile_budget))
    tile_count = math.ceil(page_count / pages_per_tile)

    # Per-page text + per-page image render.
    text_parts: list[str] = []
    page_images: list[Image.Image] = []
    for i in range(page_count):
        page = pdf[i]
        try:
            text = page.get_textpage().get_text_range()
        except Exception:
            text = ""
        if len(text.strip()) >= MIN_PAGE_TEXT_CHARS:
            text_parts.append(text)
        try:
            page_images.append(page.render(scale=PDF_RENDER_SCALE).to_pil())
        except Exception as e:
            raise PdfRasterizationError(f"Failed to render PDF page {i + 1}: {e}") from e

    # Stitch tiles. No textual page markers — printed page numbers and
    # journal layout in the rendered images carry all the structural signal.
    tile_data_urls: list[str] = []
    for tile_idx in range(tile_count):
        first = tile_idx * pages_per_tile
        last = min(first + pages_per_tile, page_count)
        tile_pages = page_images[first:last]
        tile_img = _stitch_vertical(tile_pages)
        url, _ = _encode_jpeg_data_url(tile_img)
        tile_data_urls.append(url)

    full_text = "\n\n".join(text_parts)
    total_tile_bytes = sum(len(u) for u in tile_data_urls) * 3 // 4
    logger.info(
        "Rasterized PDF: %d pages → %d tiles (%d pages/tile), %d text chars, ~%d KB image bytes",
        page_count, tile_count, pages_per_tile, len(full_text), total_tile_bytes // 1024,
    )
    return full_text, tile_data_urls
