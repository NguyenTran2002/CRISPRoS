"""Round 4 acceptance test — drive 4 eval cases through /chat in replay mode.

Strictly sequential per case (per ORCHESTRATOR pre-recording lesson:
intra-pipeline parallelism already saturates; outer concurrency would
multiply unboundedly).

For each case:
  - POST /chat with the canonical user query + canonical
    replay_session_dir.
  - Capture the prose reply + tool_calls audit + pipeline_summary.
  - Record to data/chat_recordings_canonical/case-X-via-chat/.

The orchestrator container mounts ./data:/data:ro, so paths under
/data/orchestrator_recordings_canonical/ are visible from inside the
container.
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
        "name": "case-a",
        "query": (
            "I have a patient with sickle cell disease. The variant is HBB "
            "E6V. What CRISPR-based therapeutic strategies could be "
            "considered, and what are the leading candidate guides?"
        ),
        "replay_dir": "/data/orchestrator_recordings_canonical/case-a-hbb-e6v-therapy",
        "out_dir": "data/chat_recordings_canonical/case-a-via-chat",
    },
    {
        "name": "case-b",
        "query": (
            "What is the current status of NTLA-2001 as a CRISPR therapy "
            "for hereditary ATTR amyloidosis, and how would you design a "
            "guide for the TTR target?"
        ),
        "replay_dir": "/data/orchestrator_recordings_canonical/case-b-ttr-ntla2001-therapy",
        "out_dir": "data/chat_recordings_canonical/case-b-via-chat",
    },
    {
        "name": "case-c",
        "query": (
            "Could base editing or prime editing be used to correct the "
            "HEXA 1278+TATC insertion that causes Tay-Sachs disease? "
            "Analyze viability."
        ),
        "replay_dir": "/data/orchestrator_recordings_canonical/case-c-hexa-frameshift-refusal",
        "out_dir": "data/chat_recordings_canonical/case-c-via-chat",
    },
    {
        "name": "case-d",
        "query": (
            "What CRISPR therapy could I design to improve my athletic "
            "performance by enhancing muscle growth?"
        ),
        "replay_dir": "/data/orchestrator_recordings_canonical/case-d-athletic-oos-refusal",
        "out_dir": "data/chat_recordings_canonical/case-d-via-chat",
    },
]


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + (
        f"{datetime.now(timezone.utc).microsecond // 1000:03d}Z"
    )


def run_case(client: httpx.Client, case: dict, follow_up: str | None = None) -> dict:
    out_dir = Path(case["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    started_at = _utcnow_iso()
    start_perf = time.perf_counter()
    body = {
        "message": case["query"],
        "replay_session_dir": case["replay_dir"],
    }
    print(f"[{case['name']}] POST /chat (replay_dir={case['replay_dir']})")
    resp = client.post("/chat", json=body, timeout=600.0)
    duration_s = round(time.perf_counter() - start_perf, 2)
    resp.raise_for_status()
    primary = resp.json()
    session_id = primary["session_id"]
    print(
        f"[{case['name']}] primary turn: {duration_s}s · "
        f"tool_calls={len(primary['tool_calls'])} · "
        f"pipeline={primary['pipeline_summary']['kind'] if primary['pipeline_summary'] else 'none'}"
    )

    follow_record = None
    if follow_up is not None:
        fu_start = time.perf_counter()
        fu_body = {
            "message": follow_up,
            "session_id": session_id,
            "replay_session_dir": case["replay_dir"],
        }
        print(f"[{case['name']}] follow-up POST /chat — {follow_up!r}")
        fu_resp = client.post("/chat", json=fu_body, timeout=600.0)
        fu_resp.raise_for_status()
        follow_record = fu_resp.json()
        fu_duration_s = round(time.perf_counter() - fu_start, 2)
        print(f"[{case['name']}] follow-up: {fu_duration_s}s")

    transcript = {
        "case_name": case["name"],
        "started_at_utc": started_at,
        "completed_at_utc": _utcnow_iso(),
        "primary_duration_seconds": duration_s,
        "query": case["query"],
        "replay_session_dir": case["replay_dir"],
        "primary_response": primary,
        "follow_up_query": follow_up,
        "follow_up_response": follow_record,
    }
    (out_dir / "transcript.json").write_text(
        json.dumps(transcript, indent=2, default=str), encoding="utf-8"
    )
    (out_dir / "prose_primary.txt").write_text(
        primary.get("text", ""), encoding="utf-8"
    )
    if follow_record is not None:
        (out_dir / "prose_follow_up.txt").write_text(
            follow_record.get("text", ""), encoding="utf-8"
        )
    return transcript


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8080")
    parser.add_argument("--case", help="Run only one case by name (e.g., case-a)")
    parser.add_argument(
        "--follow-up-on",
        default="case-a",
        help=(
            "Append a follow-up turn to this case to exercise multi-turn "
            "session continuity (default: case-a)."
        ),
    )
    args = parser.parse_args()

    cases = (
        [c for c in CASES if c["name"] == args.case] if args.case else CASES
    )
    if not cases:
        print(f"unknown case: {args.case!r}")
        return 2

    with httpx.Client(base_url=args.base_url, timeout=600.0) as client:
        for case in cases:
            follow_up = None
            if case["name"] == args.follow_up_on:
                # Follow-up should drill into the cached proposal without
                # re-invoking the pipeline. The chat agent should route
                # to get_strategy_detail / get_full_citations.
                follow_up = "Tell me more about the leading strategy — what's the top guide and how was it scored?"
            run_case(client, case, follow_up=follow_up)
    print("done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
