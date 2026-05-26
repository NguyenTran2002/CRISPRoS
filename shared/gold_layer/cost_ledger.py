"""Persistent cost ledger for Stage 4 extraction.

Tracks per-call GPT-5.5 cost and enforces a hard cap. Persisted as a
JSON file under `gold-layer/v0.1/cost-ledger.json` so a crashed run can
resume without losing the running total.
"""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path


class BudgetExceeded(Exception):
    """Raised when a call would push total spend above the configured cap."""


@dataclass
class CostEntry:
    test_case_id: str
    category: str
    cost_usd: float
    prompt_tokens: int
    completion_tokens: int
    cached_tokens: int
    reasoning_tokens: int


@dataclass
class Ledger:
    """In-memory ledger backed by an on-disk JSON file."""

    path: Path
    cap_usd: float
    entries: list[CostEntry] = field(default_factory=list)
    _lock: "threading.Lock" = field(default_factory=lambda: threading.Lock(), repr=False)

    @property
    def total_usd(self) -> float:
        return sum(e.cost_usd for e in self.entries)

    def projected_total(self, additional_usd: float) -> float:
        return self.total_usd + additional_usd

    def record(self, entry: CostEntry) -> None:
        with self._lock:
            self.entries.append(entry)
            self._persist()

    def enforce_cap(self, projected_additional_usd: float = 0.0) -> None:
        """Raise BudgetExceeded if the cap would be crossed.

        Pass `projected_additional_usd` to gate a single future call before
        it runs. Pass 0.0 to check the current running total only.
        """
        if self.projected_total(projected_additional_usd) > self.cap_usd:
            raise BudgetExceeded(
                f"GPT-5.5 spend would reach "
                f"${self.projected_total(projected_additional_usd):.2f} "
                f"(cap ${self.cap_usd:.2f})"
            )

    def _persist(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "cap_usd": self.cap_usd,
            "total_usd": self.total_usd,
            "entries": [asdict(e) for e in self.entries],
        }
        self.path.write_text(json.dumps(payload, indent=2))

    @classmethod
    def load_or_create(cls, path: Path, cap_usd: float) -> "Ledger":
        ledger = cls(path=path, cap_usd=cap_usd)
        if path.exists():
            try:
                data = json.loads(path.read_text())
                for e in data.get("entries", []):
                    ledger.entries.append(CostEntry(**e))
            except (json.JSONDecodeError, TypeError, ValueError):
                # Corrupted ledger — start fresh, but don't overwrite until
                # the first new record lands.
                pass
        return ledger
