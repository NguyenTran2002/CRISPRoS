// Discriminated-union types for the SSE events emitted by /chat/stream.
// One variant per backend `_emit_sse` call; see services/orchestrator/
// {app.py, chat_agent.py, pipeline.py} for the producer side.

import type { ChatResponse } from "./api";

// --- Chat-agent loop events (emitted by chat_agent.py) ---

export interface ChatTurnStartEvent {
  event: "chat_turn_start";
  session_id: string;
  history_len: number;
  msg_len: number;
}

export interface ChatLlmCallStartEvent {
  event: "chat_llm_call_start";
  iteration: number;
}

export interface ChatLlmResponseEvent {
  event: "chat_llm_response";
  iteration: number;
  tool_call_count: number;
  reasoning_content: string;
  content_preview: string;
}

export interface ChatToolDispatchStartEvent {
  event: "chat_tool_dispatch_start";
  iteration: number;
  tool_call_id: string;
  tool_name: string;
  arguments: Record<string, unknown>;
}

export interface ChatToolDispatchResultEvent {
  event: "chat_tool_dispatch_result";
  iteration: number;
  tool_call_id: string;
  tool_name: string;
  ok: boolean;
  error: string | null;
  result_preview: string;
}

export interface ChatTurnCompleteEvent {
  event: "chat_turn_complete";
  session_id: string;
  text_len: number;
  tool_call_count: number;
  pipeline_invoked: boolean;
}

// --- Pipeline events (re-emitted from pipeline._trace) ---
// The payload shape varies per `event` field inside `pipeline_event`;
// we keep it loose because the reducer only switches on the inner
// `event` string for rendering.

export interface PipelineEventEvent {
  event: "pipeline_event";
  // The inner event dict shape — `event` here is the pipeline-event name.
  // Reducer pulls out `event`, `phase`, `phase_name`, `tool_name`, etc.
  [key: string]: unknown;
}

// --- Terminal events ---

export interface ChatCompleteEvent {
  event: "chat_complete";
  session_id: string;
  text: string;
  tool_calls: ChatResponse["tool_calls"];
  pipeline_summary: ChatResponse["pipeline_summary"];
}

export interface ChatErrorEvent {
  event: "chat_error";
  error: string;
}

export type SseEvent =
  | ChatTurnStartEvent
  | ChatLlmCallStartEvent
  | ChatLlmResponseEvent
  | ChatToolDispatchStartEvent
  | ChatToolDispatchResultEvent
  | ChatTurnCompleteEvent
  | PipelineEventEvent
  | ChatCompleteEvent
  | ChatErrorEvent;
