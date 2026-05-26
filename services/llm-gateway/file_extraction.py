"""Server-side text extraction for file attachments on vision-only models.

Used by models with `supports_file_via_extraction=True` (currently only
Kimi K2.6) to read the full content of text-bearing files alongside the
user's message. No truncation is applied — if the user attaches a huge
file, the provider's context limit is the natural ceiling.
"""

import logging

logger = logging.getLogger(__name__)

# File extensions whose raw bytes are valid text and can be UTF-8 decoded
# directly. Matches `TEXT_PREVIEWABLE_EXTENSIONS` in the frontend.
TEXT_EXTRACTABLE_EXTENSIONS: tuple[str, ...] = (
    ".txt", ".csv", ".md",
    ".py", ".js", ".ts", ".tsx", ".jsx", ".css", ".json",
    ".yaml", ".yml", ".toml", ".sh", ".sql", ".go", ".rs",
    ".java", ".c", ".cpp", ".h", ".rb", ".php",
)


def is_text_extractable(filename: str | None) -> bool:
    if not filename:
        return False
    lower = filename.lower()
    return any(lower.endswith(ext) for ext in TEXT_EXTRACTABLE_EXTENSIONS)


def decode_file_text(file_bytes: bytes) -> str:
    """UTF-8 decode with replacement for invalid bytes. Never raises."""
    try:
        return file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        logger.info("File contained non-UTF-8 bytes; decoding with replacement")
        return file_bytes.decode("utf-8", errors="replace")
