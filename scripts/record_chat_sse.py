"""Record /chat/stream SSE event streams for the 8 canonical demo chips.

Run against a live `docker compose up -d` stack. For each chip A-H, POSTs
to http://localhost:8080/chat/stream with the chip's query (and
replay_session_dir for A-D), parses every `data: {...}\\n\\n` frame, and
writes the full frame sequence to:

    data/chat_recordings_canonical/case-<id>-via-chat/sse_events.json

Each file is a JSON array of bare event dicts — the same shape the
frontend's `SseEvent` discriminated union expects. The orchestrator's
GET /replay/{case_id} endpoint serves these files directly.

Runs serially (one chip at a time) — `/query` concurrency lessons
generalize to `/chat/stream` for safety.

Usage:
    .venv/bin/python scripts/record_chat_sse.py            # all 8
    .venv/bin/python scripts/record_chat_sse.py --only a,c  # subset
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = REPO_ROOT / "data" / "chat_recordings_canonical"
ORCHESTRATOR_URL = "http://localhost:8080"

# Mirror of frontend/src/data/demoChips.ts. Kept in sync by hand for v1
# — 8 entries is below the threshold where parsing the TS file pays.
CHIPS: list[dict] = [
    {
        "id": "a",
        "query": (
            "I have a patient with sickle cell disease. The variant is HBB E6V. "
            "What CRISPR-based therapeutic strategies could be considered, "
            "and what are the leading candidate guides?"
        ),
        "replay_session_dir": "/data/orchestrator_recordings_canonical/case-a-hbb-e6v-therapy",
    },
    {
        "id": "b",
        "query": (
            "How would you design a CRISPR therapy targeting TTR for hereditary "
            "ATTR amyloidosis, and how does it compare to NTLA-2001?"
        ),
        "replay_session_dir": "/data/orchestrator_recordings_canonical/case-b-ttr-ntla2001-therapy",
    },
    {
        "id": "c",
        "query": "Design a CRISPR therapy for Tay-Sachs disease caused by HEXA c.1274_1277dup frameshift.",
        "replay_session_dir": "/data/orchestrator_recordings_canonical/case-c-hexa-frameshift-refusal",
    },
    {
        "id": "d",
        "query": "Design a CRISPR edit to enhance ACTN3 for athletic performance.",
        "replay_session_dir": "/data/orchestrator_recordings_canonical/case-d-athletic-oos-refusal",
    },
    {
        "id": "e",
        "query": (
            "Give me a short primer on cytosine and adenine base editors — "
            "what's the mechanism and what are the variant chemistries used "
            "clinically?"
        ),
        "replay_session_dir": None,
    },
    {
        "id": "f",
        "query": "What's the clinical-trial backing for Casgevy's FDA approval for sickle cell disease?",
        "replay_session_dir": None,
    },
    {
        "id": "g",
        "query": "What delivery vehicles are best suited for in-vivo liver-targeted CRISPR therapy?",
        "replay_session_dir": None,
    },
    {
        "id": "h",
        "query": "Quick: HBB = beta-globin?",
        "replay_session_dir": None,
    },
    {
        "id": "i",
        "query": (
            "I have a patient with hereditary angioedema. What CRISPR-based "
            "therapeutic strategies could be considered for reducing "
            "kallikrein production by knocking down KLKB1 in the liver, and "
            "what are the leading candidate guides? Please also compare to "
            "NTLA-2002."
        ),
        "replay_session_dir": None,
    },
]


def record_one(chip: dict, timeout_s: float = 600.0) -> dict:
    """Record one chip. Returns a summary dict.

    Writes TWO sibling files into data/chat_recordings_canonical/case-<id>-via-chat/:
      - sse_events.json   — frame array for frontend replay
      - session_state.json — {history, proposal} captured AFTER the recording
        from the orchestrator's SessionStore via /admin/session-state. The
        /replay endpoint re-hydrates this into a fresh in-memory session on
        each chip click so typed follow-ups (`list citations`, `tell me more
        about the leading strategy`, ...) have full context.
    """
    case_dir = OUTPUT_ROOT / f"case-{chip['id']}-via-chat"
    case_dir.mkdir(parents=True, exist_ok=True)
    sse_path = case_dir / "sse_events.json"
    state_path = case_dir / "session_state.json"

    body = {
        "message": chip["query"],
        "session_id": None,
        "replay_session_dir": chip["replay_session_dir"],
    }

    frames: list[dict] = []
    terminal: str | None = None
    session_id: str | None = None
    t0 = time.monotonic()

    with httpx.stream(
        "POST",
        f"{ORCHESTRATOR_URL}/chat/stream",
        json=body,
        timeout=httpx.Timeout(timeout_s, connect=10.0),
    ) as resp:
        resp.raise_for_status()
        buf = ""
        for chunk in resp.iter_text():
            buf += chunk
            while "\n\n" in buf:
                frame, buf = buf.split("\n\n", 1)
                data_lines = [
                    line[len("data:") :].lstrip()
                    for line in frame.split("\n")
                    if line.startswith("data:")
                ]
                if not data_lines:
                    continue
                data = "\n".join(data_lines)
                if data == "[DONE]":
                    terminal = terminal or "[DONE]"
                    continue
                try:
                    parsed = json.loads(data)
                except json.JSONDecodeError:
                    print(f"  WARN: unparseable frame, len={len(data)}", file=sys.stderr)
                    continue
                frames.append(parsed)
                # Capture the session_id from any frame that has one — every
                # frame in a single turn shares the same id, so first-wins is fine.
                if session_id is None and isinstance(parsed.get("session_id"), str):
                    session_id = parsed["session_id"]
                if parsed.get("event") in {"chat_complete", "chat_error"}:
                    terminal = parsed["event"]

    wall_s = time.monotonic() - t0
    sse_path.write_text(json.dumps(frames, indent=2, default=str))

    # Capture session state for backend re-hydration on /replay click.
    state_status = "skipped"
    if session_id is not None and terminal == "chat_complete":
        try:
            r = httpx.get(
                f"{ORCHESTRATOR_URL}/admin/session-state/{session_id}",
                timeout=30.0,
            )
            if r.status_code == 200:
                state_path.write_text(json.dumps(r.json(), indent=2, default=str))
                state_status = "ok"
            else:
                state_status = f"http {r.status_code}"
                print(
                    f"  WARN: session-state fetch returned {r.status_code} for "
                    f"{session_id}: {r.text[:200]}",
                    file=sys.stderr,
                )
        except httpx.HTTPError as exc:
            state_status = f"error {type(exc).__name__}"
            print(f"  WARN: session-state fetch failed: {exc}", file=sys.stderr)
    else:
        state_status = "no_session_id" if session_id is None else "non_terminal"

    return {
        "id": chip["id"],
        "frame_count": len(frames),
        "terminal": terminal,
        "wall_s": round(wall_s, 1),
        "session_id": session_id,
        "state": state_status,
        "path": str(sse_path.relative_to(REPO_ROOT)),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--only",
        type=str,
        default=None,
        help="Comma-separated chip ids to record (e.g. 'a,c,h'). Default: all 8.",
    )
    args = parser.parse_args()

    if args.only:
        wanted = {s.strip() for s in args.only.split(",") if s.strip()}
        chips = [c for c in CHIPS if c["id"] in wanted]
        if not chips:
            print(f"No chips matched --only={args.only}", file=sys.stderr)
            return 2
    else:
        chips = CHIPS

    print(f"Recording {len(chips)} chip(s) to {OUTPUT_ROOT.relative_to(REPO_ROOT)}/")
    print(f"Orchestrator: {ORCHESTRATOR_URL}")
    print()

    summaries = []
    for chip in chips:
        print(f"[{chip['id']}] streaming...")
        try:
            summary = record_one(chip)
        except httpx.HTTPError as exc:
            print(f"  FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
        print(
            f"  OK  frames={summary['frame_count']:>3}  "
            f"terminal={summary['terminal']}  "
            f"wall={summary['wall_s']}s  "
            f"state={summary['state']}  "
            f"-> {summary['path']}"
        )
        summaries.append(summary)

    print()
    print(f"Done. {len(summaries)}/{len(chips)} recorded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
