// Pipeline-card state transformer for the /chat/stream event flow.
// Inspired by AskQL's chicagoReducer pattern (proprietary; not copied).
// Original implementation tailored to CRISPRoS's SSE event taxonomy.

import type {
  ChatPipelineSummary,
  ChatResponse,
  ChatToolCallSummary,
} from "../types/api";
import type { SseEvent } from "../types/events";

export type CardKind =
  | "reasoning"
  | "tool_call"
  | "phase"
  | "phase5_fanout"
  | "pipeline_terminal"
  | "phase_internal_error";

export type CardStatus = "loading" | "complete" | "error";

export interface PipelineCard {
  id: string;
  kind: CardKind;
  title: string;
  subtitle?: string;
  status: CardStatus;
  isCollapsed: boolean;
  data: Record<string, unknown>;
  timestamp: number;
}

export type ChatMessage =
  | { kind: "user"; content: string }
  | {
      kind: "assistant";
      text: string;
      tool_calls: ChatToolCallSummary[];
      pipeline_summary: ChatPipelineSummary | null;
      cards: PipelineCard[];
      // The session_id active at the moment this assistant message was
      // produced. Captured so drill-down endpoints (citations / strategy
      // detail / source briefs) keep pointing at THIS message's cached
      // proposal even after later turns (chip clicks or typed follow-ups)
      // mint a new session_id on the global state.
      session_id: string;
    }
  | { kind: "error"; message: string };

export interface ChatState {
  messages: ChatMessage[];
  // In-flight cards for the current turn.
  activeCards: PipelineCard[];
  // Whether a request is currently streaming.
  isStreaming: boolean;
  // Live session id (persists across turns when reused).
  sessionId: string | null;
}

export const initialChatState: ChatState = {
  messages: [],
  activeCards: [],
  isStreaming: false,
  sessionId: null,
};

let _cardCounter = 0;
export function nextCardId(): string {
  _cardCounter += 1;
  return `card-${_cardCounter}`;
}
function resetCardCounter(): void {
  _cardCounter = 0;
}

const PIPELINE_PHASE_NAMES: Record<number, string> = {
  1: "Intake",
  2: "Resolution",
  3: "Characterization",
  4: "Strategy",
  5: "Design",
  6: "Contextualization",
  7: "Synthesis",
};

const CHAT_TOOL_LABELS: Record<string, string> = {
  invoke_design_pipeline: "Design pipeline (7 phases)",
  query_strategy_taxonomy: "Strategy taxonomy",
  query_delivery: "Delivery subsystem",
  query_clinical_pipeline: "Clinical pipeline",
  resolve_entity: "Entity resolution",
  get_strategy_detail: "Strategy detail (drill-down)",
  get_full_citations: "Full citations",
};

export type Action =
  | { type: "USER_SUBMIT"; content: string }
  | { type: "STREAM_START" }
  | { type: "SSE_EVENT"; event: SseEvent }
  | { type: "STREAM_ERROR"; error: string }
  | { type: "STREAM_DONE" }
  | { type: "RESET" }
  | { type: "TOGGLE_CARD"; cardId: string };

function updateLastCardOf(
  cards: PipelineCard[],
  predicate: (c: PipelineCard) => boolean,
  patch: Partial<PipelineCard>,
): PipelineCard[] {
  // Update the LATEST matching card (last in array). Pipeline events
  // can have parallel cards (Phase 5 fan-out), so "last matching" is
  // the canonical "the one we just started".
  for (let i = cards.length - 1; i >= 0; i--) {
    if (predicate(cards[i])) {
      const next = [...cards];
      next[i] = { ...next[i], ...patch };
      return next;
    }
  }
  return cards;
}

function handlePipelineEvent(
  state: ChatState,
  evt: Record<string, unknown>,
): ChatState {
  const name = String(evt.event ?? "unknown_pipeline_event");
  const phase = typeof evt.phase === "number" ? evt.phase : undefined;
  const ts = Date.now();

  switch (name) {
    case "pipeline_start":
      return {
        ...state,
        activeCards: [
          ...state.activeCards,
          {
            id: nextCardId(),
            kind: "phase",
            title: "Pipeline starting",
            subtitle: "7-phase design run",
            status: "loading",
            isCollapsed: true,
            data: { ...evt },
            timestamp: ts,
          },
        ],
      };

    case "phase_start": {
      if (phase === undefined) return state;
      const label = PIPELINE_PHASE_NAMES[phase] ?? `Phase ${phase}`;
      return {
        ...state,
        activeCards: [
          ...state.activeCards,
          {
            id: nextCardId(),
            kind: "phase",
            title: `Phase ${phase} — ${label}`,
            subtitle: "running",
            status: "loading",
            isCollapsed: true,
            data: { ...evt, phaseNumber: phase },
            timestamp: ts,
          },
        ],
      };
    }

    case "phase_advance": {
      if (phase === undefined) return state;
      return {
        ...state,
        activeCards: updateLastCardOf(
          state.activeCards,
          (c) =>
            c.kind === "phase" &&
            c.status === "loading" &&
            (c.data as { phaseNumber?: number }).phaseNumber === phase,
          { status: "complete", subtitle: "advanced" },
        ),
      };
    }

    case "phase5_fanout":
      return {
        ...state,
        activeCards: [
          ...state.activeCards,
          {
            id: nextCardId(),
            kind: "phase5_fanout",
            title: "Phase 5 fanout",
            subtitle: Array.isArray(evt.strategies)
              ? `strategies: ${(evt.strategies as string[]).join(", ")}`
              : undefined,
            status: "complete",
            isCollapsed: true,
            data: { ...evt },
            timestamp: ts,
          },
        ],
      };

    case "phase_terminated":
      return {
        ...state,
        activeCards: [
          ...state.activeCards,
          {
            id: nextCardId(),
            kind: "pipeline_terminal",
            title: `Phase ${phase ?? "?"} terminated`,
            subtitle: String(evt.reason_code ?? ""),
            status: "complete",
            isCollapsed: true,
            data: { ...evt },
            timestamp: ts,
          },
        ],
      };

    case "phase_internal_error":
      return {
        ...state,
        activeCards: [
          ...state.activeCards,
          {
            id: nextCardId(),
            kind: "phase_internal_error",
            title: `Phase ${phase ?? "?"} internal error`,
            subtitle: typeof evt.detail === "string" ? evt.detail.slice(0, 80) : undefined,
            status: "error",
            isCollapsed: true,
            data: { ...evt },
            timestamp: ts,
          },
        ],
      };

    case "pipeline_complete":
      return {
        ...state,
        activeCards: [
          ...state.activeCards,
          {
            id: nextCardId(),
            kind: "pipeline_terminal",
            title: "Pipeline complete",
            subtitle: typeof evt.kind === "string" ? String(evt.kind) : undefined,
            status: "complete",
            isCollapsed: true,
            data: { ...evt },
            timestamp: ts,
          },
        ],
      };

    case "tool_dispatch":
    case "tool_dispatch_failed":
    case "phase_llm_call":
    case "phase_llm_call_failed":
    case "phase5_prelude_complete":
    case "phase5_prelude_missing_target":
    case "phase5_substrategy_exception":
    case "phase_iteration_cap_hit":
    case "advance_payload_invalid":
    case "tool_args_parse_failed":
    case "phase7_rationale_pass_failed":
    case "terminate_contextualization_unavailable":
    case "termination_mixed_with_other_tool_calls":
      // These are sub-events; we don't render them as top-level cards.
      // The pipeline-level state is already represented by the active
      // phase card. We could nest these in the future.
      return state;

    default:
      return state;
  }
}

export function chatReducer(state: ChatState, action: Action): ChatState {
  switch (action.type) {
    case "USER_SUBMIT":
      return {
        ...state,
        messages: [...state.messages, { kind: "user", content: action.content }],
      };

    case "STREAM_START":
      resetCardCounter();
      return { ...state, isStreaming: true, activeCards: [] };

    case "STREAM_ERROR":
      return {
        ...state,
        isStreaming: false,
        messages: [...state.messages, { kind: "error", message: action.error }],
        activeCards: [],
      };

    case "STREAM_DONE":
      // If we didn't get a chat_complete (e.g., aborted), still flip the flag.
      return { ...state, isStreaming: false };

    case "TOGGLE_CARD":
      return {
        ...state,
        activeCards: state.activeCards.map((c) =>
          c.id === action.cardId ? { ...c, isCollapsed: !c.isCollapsed } : c,
        ),
        messages: state.messages.map((m) => {
          if (m.kind !== "assistant") return m;
          return {
            ...m,
            cards: m.cards.map((c) =>
              c.id === action.cardId ? { ...c, isCollapsed: !c.isCollapsed } : c,
            ),
          };
        }),
      };

    case "RESET":
      resetCardCounter();
      return initialChatState;

    case "SSE_EVENT": {
      const e = action.event;
      const ts = Date.now();
      switch (e.event) {
        case "chat_turn_start":
          return { ...state, sessionId: e.session_id };

        case "chat_llm_call_start":
          // No card emitted for this; the matching chat_llm_response
          // will produce the reasoning card.
          return state;

        case "chat_llm_response":
          if (!e.reasoning_content) return state;
          return {
            ...state,
            activeCards: [
              ...state.activeCards,
              {
                id: nextCardId(),
                kind: "reasoning",
                title: "Reasoning",
                subtitle: `iteration ${e.iteration}`,
                status: "complete",
                isCollapsed: true,
                data: { content: e.reasoning_content },
                timestamp: ts,
              },
            ],
          };

        case "chat_tool_dispatch_start": {
          const label = CHAT_TOOL_LABELS[e.tool_name] ?? e.tool_name;
          return {
            ...state,
            activeCards: [
              ...state.activeCards,
              {
                id: nextCardId(),
                kind: "tool_call",
                title: label,
                subtitle: e.tool_name,
                status: "loading",
                isCollapsed: true,
                data: {
                  tool_call_id: e.tool_call_id,
                  tool_name: e.tool_name,
                  arguments: e.arguments,
                  result_preview: null,
                  ok: null,
                  error: null,
                },
                timestamp: ts,
              },
            ],
          };
        }

        case "chat_tool_dispatch_result":
          return {
            ...state,
            activeCards: updateLastCardOf(
              state.activeCards,
              (c) =>
                c.kind === "tool_call" &&
                (c.data as { tool_call_id?: string }).tool_call_id === e.tool_call_id,
              {
                status: e.ok ? "complete" : "error",
                data: {
                  ...((state.activeCards.find(
                    (c) =>
                      c.kind === "tool_call" &&
                      (c.data as { tool_call_id?: string }).tool_call_id === e.tool_call_id,
                  )?.data as Record<string, unknown>) ?? {}),
                  ok: e.ok,
                  error: e.error,
                  result_preview: e.result_preview,
                },
              },
            ),
          };

        case "chat_turn_complete":
          // Carry on — the chat_complete frame contains the final payload.
          return state;

        case "chat_complete": {
          const final = e as unknown as ChatResponse & { event: "chat_complete" };
          const assistant: ChatMessage = {
            kind: "assistant",
            text: final.text,
            tool_calls: final.tool_calls,
            pipeline_summary: final.pipeline_summary,
            cards: state.activeCards,
            session_id: final.session_id,
          };
          return {
            ...state,
            messages: [...state.messages, assistant],
            activeCards: [],
            sessionId: final.session_id,
          };
        }

        case "chat_error":
          return {
            ...state,
            messages: [
              ...state.messages,
              { kind: "error", message: e.error },
            ],
            activeCards: [],
          };

        case "pipeline_event":
          return handlePipelineEvent(state, e);

        default:
          return state;
      }
    }
  }
}
