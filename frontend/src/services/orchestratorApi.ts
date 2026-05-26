// SSE consumer for POST /chat/stream.
// EventSource doesn't support POST bodies; we use fetch + ReadableStream
// + a hand-rolled SSE frame parser (`data: ...\n\n` blocks).
//
// `replayCachedChat` is the chip-click companion: it fetches a cached
// event array from GET /replay/{case_id} and feeds it through the same
// handlers with short synthetic delays, producing a deterministic ~3-6s
// playback indistinguishable from a fast live run.

import type { ChatRequest } from "../types/api";
import type { SseEvent } from "../types/events";

const API_URL =
  (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8080";

export interface StreamHandlers {
  onEvent: (event: SseEvent) => void;
  onError: (error: Error) => void;
  onDone: () => void;
}

/**
 * Stream a chat turn. Returns an AbortController so the caller can
 * cancel the request mid-flight (e.g., user hits "Stop").
 */
export function streamChat(
  body: ChatRequest,
  handlers: StreamHandlers,
): AbortController {
  const controller = new AbortController();

  void (async () => {
    try {
      const res = await fetch(`${API_URL}/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
        signal: controller.signal,
      });
      if (!res.ok) {
        handlers.onError(
          new Error(`Stream HTTP ${res.status}: ${await res.text()}`),
        );
        handlers.onDone();
        return;
      }
      if (!res.body) {
        handlers.onError(new Error("Stream response has no body"));
        handlers.onDone();
        return;
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        // SSE frames are separated by blank lines (\n\n).
        let idx: number;
        while ((idx = buffer.indexOf("\n\n")) !== -1) {
          const frame = buffer.slice(0, idx);
          buffer = buffer.slice(idx + 2);
          // Each frame can have multiple "data: ..." lines; join them
          // per the SSE spec, but our producer always emits one data
          // line per frame. We still tolerate multi-line just in case.
          const lines = frame.split("\n");
          const dataLines = lines
            .filter((l) => l.startsWith("data:"))
            .map((l) => l.slice(5).trimStart());
          if (dataLines.length === 0) continue;
          const data = dataLines.join("\n");
          if (data === "[DONE]") {
            handlers.onDone();
            return;
          }
          try {
            const parsed = JSON.parse(data) as SseEvent;
            handlers.onEvent(parsed);
          } catch (err) {
            // Skip malformed frames; never abort the stream over one
            // unparseable event.
            // eslint-disable-next-line no-console
            console.warn("SSE parse error", err, data);
          }
        }
      }
      handlers.onDone();
    } catch (err) {
      if ((err as Error).name === "AbortError") {
        handlers.onDone();
        return;
      }
      handlers.onError(err as Error);
      handlers.onDone();
    }
  })();

  return controller;
}

// ---------------------------------------------------------------------------
// Cached SSE replay (chip click path)
// ---------------------------------------------------------------------------

// Synthetic inter-event delays, ms. Snappy by design — total wall is
// the sum of these over a typical 9-50 event stream, targeting ~3-6s.
// Keyed on the top-level `event` field of each frame.
const DELAY_KEY: Record<string, number> = {
  // Chat-agent loop accents
  chat_turn_start: 80,
  chat_llm_call_start: 220,
  chat_llm_response: 80,
  chat_tool_dispatch_start: 200,
  chat_tool_dispatch_result: 120,
  chat_turn_complete: 200,
  // Pipeline accents (only fire for chips that actually invoke the pipeline)
  pipeline_start: 200,
  phase_start: 220,
  phase_advance: 80,
  phase_llm_call: 90,
  tool_dispatch: 60,
  tool_dispatch_failed: 100,
  phase5_fanout: 250,
  phase5_prelude_complete: 100,
  pipeline_complete: 250,
};
const DEFAULT_DELAY_MS = 60;
// Defensive ceiling: even with a huge event stream, replay can't drag
// past this. (Sum of all events × their delays would normally land ~3-6s.)
const MAX_REPLAY_WALL_MS = 8000;

function delayFor(event: SseEvent): number {
  const key = String((event as { event?: unknown }).event ?? "");
  return DELAY_KEY[key] ?? DEFAULT_DELAY_MS;
}

/**
 * Replay a cached SSE event sequence for one of the canonical chips.
 *
 * Fetches GET /replay/{caseId} (served by the orchestrator from the
 * data/chat_recordings_canonical/ mount), then iterates events with
 * short synthetic delays. Returns an AbortController shape-compatible
 * with `streamChat()` so the Stop button path is unchanged.
 */
export function replayCachedChat(
  caseId: string,
  handlers: StreamHandlers,
): AbortController {
  const controller = new AbortController();

  void (async () => {
    let events: SseEvent[];
    try {
      const res = await fetch(`${API_URL}/replay/${caseId}`, {
        signal: controller.signal,
      });
      if (!res.ok) {
        handlers.onError(
          new Error(`Replay HTTP ${res.status}: ${await res.text()}`),
        );
        handlers.onDone();
        return;
      }
      events = (await res.json()) as SseEvent[];
    } catch (err) {
      if ((err as Error).name === "AbortError") {
        handlers.onDone();
        return;
      }
      handlers.onError(err as Error);
      handlers.onDone();
      return;
    }

    const t0 = performance.now();
    for (const event of events) {
      if (controller.signal.aborted) {
        handlers.onDone();
        return;
      }
      handlers.onEvent(event);
      // Cap total wall — past the ceiling we flush the rest with zero
      // delay so the conversation still completes deterministically.
      const elapsed = performance.now() - t0;
      const d = elapsed > MAX_REPLAY_WALL_MS ? 0 : delayFor(event);
      if (d > 0) await sleep(d, controller.signal);
    }
    handlers.onDone();
  })();

  return controller;
}

function sleep(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    if (signal.aborted) {
      resolve();
      return;
    }
    const t = setTimeout(resolve, ms);
    signal.addEventListener(
      "abort",
      () => {
        clearTimeout(t);
        resolve();
      },
      { once: true },
    );
  });
}
