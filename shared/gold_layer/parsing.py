"""Parser for `gold-layer/v0.1/test-cases.draft.md` → per-category TestCase lists.

The draft file is markdown with `## Category <CODE> — <title>` section
headers and YAML-like 5-field blocks per prompt:

  - id: a1-foo-bar
    prompt_text: "..."
    expected_failure_mode: "..."
    gold_source_hint: "..."
    notes: "..."

Multi-line values are allowed; subsequent lines that begin with at least
two spaces continue the previous field's value (YAML-style).
"""

from __future__ import annotations

import re
from pathlib import Path

from shared.gold_layer.types import TestCase

_HEADER_RE = re.compile(r"^## Category (A\d{1,2})\b")
_FIELD_RE = re.compile(r"^\s{0,2}([A-Za-z_]+):\s*(.*)$")
_ITEM_START_RE = re.compile(r"^-\s+id:\s*(\S+)\s*$")
_CONTINUATION_RE = re.compile(r"^\s{2,}(.*)$")


def _strip_quotes(value: str) -> str:
    v = value.strip()
    if (v.startswith('"') and v.endswith('"')) or (
        v.startswith("'") and v.endswith("'")
    ):
        return v[1:-1]
    return v


def parse_test_cases(draft_path: Path) -> dict[str, list[TestCase]]:
    """Return a map of category code -> ordered list of TestCase."""
    by_cat: dict[str, list[TestCase]] = {}
    current_cat: str | None = None
    current_id: str | None = None
    current_fields: dict[str, str] = {}
    current_key: str | None = None

    def _flush() -> None:
        nonlocal current_id, current_fields, current_key
        if current_id is None or current_cat is None:
            current_id = None
            current_fields = {}
            current_key = None
            return
        # Build TestCase. Missing optional fields are None.
        tc = TestCase(
            id=current_id,
            category=current_cat,
            prompt_text=_strip_quotes(current_fields.get("prompt_text", "")),
            expected_failure_mode=_strip_quotes(
                current_fields.get("expected_failure_mode", "")
            ),
            gold_source_hint=_strip_quotes(current_fields.get("gold_source_hint", "")),
            notes=(
                _strip_quotes(current_fields["notes"])
                if "notes" in current_fields
                else None
            ),
        )
        by_cat.setdefault(current_cat, []).append(tc)
        current_id = None
        current_fields = {}
        current_key = None

    for raw in draft_path.read_text().splitlines():
        line = raw.rstrip()
        m_header = _HEADER_RE.match(line)
        if m_header:
            _flush()
            current_cat = m_header.group(1)
            continue
        m_item = _ITEM_START_RE.match(line)
        if m_item:
            _flush()
            current_id = m_item.group(1)
            current_fields = {}
            current_key = "id"
            continue
        m_field = _FIELD_RE.match(line)
        if m_field and current_id is not None:
            key = m_field.group(1)
            if key in {
                "id",
                "prompt_text",
                "expected_failure_mode",
                "gold_source_hint",
                "notes",
            }:
                current_fields[key] = m_field.group(2).strip()
                current_key = key
                continue
        m_cont = _CONTINUATION_RE.match(line)
        if m_cont and current_key is not None and current_id is not None:
            # Continuation of the previous field. Append with a space.
            existing = current_fields.get(current_key, "")
            current_fields[current_key] = (existing + " " + m_cont.group(1)).strip()

    _flush()
    return by_cat
