"""Build the OpenAI multimodal `content` array from gateway attachments.

This is a stripped port of `_build_multimodal_content` in
MyLLM/backend/app/services/llm_service.py:166-285 — same behavior for the
three attachment kinds Kimi K2.6 cares about, with the GridFS / file_id /
OpenRouter / Vertex branches deleted.

Behavior by kind:
- `image`: emitted as a single `{"type": "image_url", "image_url": {"url": data_uri}}` part.
- `pdf`: passed through `pdf_service.rasterize_pdf`, producing a plain
  concatenation of per-page text (no page markers — the model reads
  printed page numbers from the rendered images) and one or more
  vertically-stitched JPEG tiles. The text block is prepended to the
  user message text as `<pdf_attachment>...</pdf_attachment>`; the tile
  data URIs are appended as `image_url` parts.
- `text_file`: UTF-8 decoded by `file_extraction.decode_file_text` and
  prepended to the user text as a `<file filename="...">...</file>` block.

The final element of the returned list is always the `{"type": "text",
"text": ...}` part carrying the user's prose (with any prepended extraction
blocks).
"""

from __future__ import annotations

import base64

from file_extraction import decode_file_text
from pdf_service import PdfRasterizationError, rasterize_pdf
from schemas import Attachment


class MultimodalBuildError(Exception):
    """Raised when an attachment cannot be turned into a content part."""


def build_multimodal_content(text: str, attachments: list[Attachment]) -> list[dict]:
    """Return the OpenAI `content` array for a single user message."""
    content: list[dict] = []
    extracted_blocks: list[str] = []

    for att in attachments:
        raw = base64.b64decode(att.data_b64)

        if att.kind == "pdf":
            try:
                page_text, tile_urls = rasterize_pdf(raw)
            except PdfRasterizationError as exc:
                raise MultimodalBuildError(str(exc)) from exc
            label = att.filename or "attachment.pdf"
            extracted_blocks.append(
                f'<pdf_attachment filename="{label}">\n{page_text}\n</pdf_attachment>'
            )
            for url in tile_urls:
                content.append({"type": "image_url", "image_url": {"url": url}})
            continue

        if att.kind == "text_file":
            label = att.filename or "attachment.txt"
            extracted_blocks.append(
                f'<file filename="{label}">\n{decode_file_text(raw)}\n</file>'
            )
            continue

        if att.kind == "image":
            data_uri = f"data:{att.media_type};base64,{att.data_b64}"
            content.append({"type": "image_url", "image_url": {"url": data_uri}})
            continue

        raise MultimodalBuildError(f"Unsupported attachment kind: {att.kind!r}")

    if extracted_blocks:
        text = "\n\n".join(extracted_blocks) + "\n\n" + text

    content.append({"type": "text", "text": text})
    return content
