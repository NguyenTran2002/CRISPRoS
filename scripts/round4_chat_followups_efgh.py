"""Cases E-H — approachable everyday questions through /chat (live, no replay).

Strictly sequential. Each case has one primary turn + one follow-up turn
in the same session to exercise multi-turn continuity. No
replay_session_dir, so the chat agent routes against the live
subsystems / tools-deterministic via the live llm-gateway.

These are NOT canonical recordings (no manifest, no orchestrator
pre-record) — they live alongside the canonical Round-4 cases as a
day-in-the-life smoke test of the conversational surface.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

CASES = [
    {
        "name": "case-e",
        "primary": "What's base editing in plain terms? When would I reach for it over a regular Cas9 knock-out?",
        "follow_up": "And how is base editing different from prime editing?",
        "out_dir": "data/chat_recordings_canonical/case-e-via-chat",
    },
    {
        "name": "case-f",
        "primary": "Is Casgevy FDA-approved, and for which patients?",
        "follow_up": "Roughly how long does the whole treatment process take for one patient?",
        "out_dir": "data/chat_recordings_canonical/case-f-via-chat",
    },
    {
        "name": "case-g",
        "primary": "What's the most reliable way to deliver CRISPR machinery into the liver?",
        "follow_up": "What about lung tissue — does that change which delivery vehicle works best?",
        "out_dir": "data/chat_recordings_canonical/case-g-via-chat",
    },
    {
        "name": "case-h",
        "primary": "Is HBB the same as beta-globin?",
        "follow_up": "Which chromosome is it on?",
        "out_dir": "data/chat_recordings_canonical/case-h-via-chat",
    },
]


def _utcnow_iso() -> str:
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"


def run_case(client: httpx.Client, case: dict) -> dict:
    out_dir = Path(case["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    started_at = _utcnow_iso()

    print(f"[{case['name']}] primary POST /chat — {case['primary']!r}")
    t0 = time.perf_counter()
    primary_resp = client.post(
        "/chat", json={"message": case["primary"]}, timeout=600.0
    )
    primary_dur = round(time.perf_counter() - t0, 2)
    primary_resp.raise_for_status()
    primary = primary_resp.json()
    session_id = primary["session_id"]
    tool_names = [tc["name"] for tc in primary["tool_calls"]]
    print(
        f"[{case['name']}] primary: {primary_dur}s · "
        f"tools={tool_names or '[]'} · "
        f"text_len={len(primary.get('text', ''))}"
    )

    print(f"[{case['name']}] follow-up POST /chat — {case['follow_up']!r}")
    t1 = time.perf_counter()
    fu_resp = client.post(
        "/chat",
        json={"message": case["follow_up"], "session_id": session_id},
        timeout=600.0,
    )
    fu_dur = round(time.perf_counter() - t1, 2)
    fu_resp.raise_for_status()
    fu = fu_resp.json()
    fu_tool_names = [tc["name"] for tc in fu["tool_calls"]]
    print(
        f"[{case['name']}] follow-up: {fu_dur}s · "
        f"tools={fu_tool_names or '[]'} · "
        f"text_len={len(fu.get('text', ''))}"
    )

    transcript = {
        "case_name": case["name"],
        "started_at_utc": started_at,
        "completed_at_utc": _utcnow_iso(),
        "primary_duration_seconds": primary_dur,
        "follow_up_duration_seconds": fu_dur,
        "session_id": session_id,
        "primary_query": case["primary"],
        "primary_response": primary,
        "follow_up_query": case["follow_up"],
        "follow_up_response": fu,
    }
    (out_dir / "transcript.json").write_text(
        json.dumps(transcript, indent=2, default=str), encoding="utf-8"
    )
    (out_dir / "prose_primary.txt").write_text(
        primary.get("text", ""), encoding="utf-8"
    )
    (out_dir / "prose_follow_up.txt").write_text(
        fu.get("text", ""), encoding="utf-8"
    )
    return transcript


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8080")
    parser.add_argument("--case", help="Run only one case by name (e.g., case-e)")
    args = parser.parse_args()

    cases = [c for c in CASES if c["name"] == args.case] if args.case else CASES
    if not cases:
        print(f"unknown case: {args.case!r}")
        return 2

    with httpx.Client(base_url=args.base_url, timeout=600.0) as client:
        for case in cases:
            run_case(client, case)
    print("done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
