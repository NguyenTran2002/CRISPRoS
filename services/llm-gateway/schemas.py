"""Request and response schemas for the /v1/chat/completions surface.

The Pydantic shapes are intentionally narrower than OpenAI's spec — the
gateway has one model and one wire path. Attachments are inline base64 only;
no file_id / GridFS / multipart upload (Stage 3 callers will be small batch
scripts and can pre-encode).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

AttachmentKind = Literal["image", "pdf", "text_file"]
# `tool` role carries a function-tool result back to the model; the
# gateway propagates `tool_call_id` on the OpenAI-wire shape for that
# case (see `service._render_message`).
MessageRole = Literal["system", "user", "assistant", "tool"]


class Attachment(BaseModel):
    """A single inline attachment on a user message.

    `image`: PNG/JPEG/etc, sent as an OpenAI `image_url` data-URI part.
    `pdf`: rasterized + text-extracted via pdf_service before send. The PDF
           never reaches Fireworks as a `file` part — only as
           pre-extracted text + JPEG tiles, because Kimi K2.6 is vision-only
           (no native file_upload support, hence `supports_file_via_extraction`).
    `text_file`: UTF-8-decoded and prepended as a `<file>` block to the user
                 message text.
    """

    kind: AttachmentKind
    media_type: str = Field(
        description="MIME type, e.g. image/png, application/pdf, text/plain"
    )
    filename: str | None = None
    data_b64: str = Field(description="Base64-encoded attachment bytes")


class ChatMessage(BaseModel):
    role: MessageRole
    content: str
    attachments: list[Attachment] | None = None
    # Required on role="tool" messages; ignored on other roles.
    tool_call_id: str | None = None
    # Echoes a prior LLM turn's `tool_calls` back into context history on
    # a role="assistant" message. CLIENT-SIDE FLATTENED SHAPE on the wire
    # into the gateway: `[{id, name, arguments_json}, ...]` (mirrors
    # `shared.llm_client.ToolCall`). `_render_message` translates this
    # into the OpenAI-native nested `{id, type, function:{name, arguments}}`
    # shape before send. Wire-parity principle (Stage-6 Phase G):
    # whatever fields the model emits on turn N must come back natively
    # on turn N+1 — JSON-serializing tool_calls into `content` breaks
    # Kimi K2.6 multi-turn coherence.
    tool_calls: list[dict] | None = None
    # Echoes a prior LLM turn's `reasoning_content` (the Fireworks/Kimi
    # thinking trace). Kimi K2.6 multi-turn tool-calling REQUIRES this be
    # preserved in context (per Moonshot docs); the gateway forwards it
    # on the wire only when non-empty.
    reasoning_content: str | None = None


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(description="Conversation history + new turn")
    # Optional system prompt; if provided it is prepended to messages and any
    # explicit system message in `messages` is left in place after it (last
    # wins per OpenAI convention).
    system: str | None = None
    model: str | None = Field(
        default=None,
        description="Optional override; defaults to Kimi K2.6.",
    )
    temperature: float = 1.0
    top_p: float = 0.95
    max_tokens: int | None = None
    # Fireworks-specific knobs.
    reasoning_enabled: bool = True
    # OpenAI-specific knob (forwarded only when the resolved model has
    # `supports_reasoning_effort=True`). Accepts "none", "low", "medium",
    # "high", "xhigh". "xhigh" is the documented tier for "hardest
    # asynchronous agentic tasks or evals" — used for Stage 4 extraction.
    reasoning_effort: str | None = None
    # JSON-schema structured-output (OpenAI Chat Completions response_format)
    # — opaque pass-through; the gateway forwards as-is.
    response_format: dict | None = None
    # OpenAI-format function-tool specs; opaque pass-through. The gateway
    # forwards verbatim on both Fireworks and OpenAI branches (the wire shape
    # is identical across providers). Stage-6 agent loop populates this.
    tools: list[dict] | None = None
    # OpenAI-format tool selection — "auto" | "none" | "required" | a
    # {"type":"function","function":{"name":"..."}} dict pinning a specific tool.
    tool_choice: str | dict | None = None
    conversation_id: str | None = Field(
        default=None,
        description=(
            "Opaque conversation key. Forwarded as the OpenAI `user` field "
            "so Fireworks pins follow-up turns to the same backend for "
            "KV-cache hits. Also forwarded on OpenAI calls."
        ),
    )


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cached_tokens: int = 0
    reasoning_tokens: int = 0
    cost_usd: float


class ToolCall(BaseModel):
    """OpenAI-format tool call returned by the model.

    Mirrors the OpenAI Chat Completions `tool_calls[*]` shape. `function`
    is an opaque dict carrying `{"name": str, "arguments": str}` where
    arguments is the model's stringified JSON (callers parse it). This
    keeps the gateway agnostic to specific tool argument schemas.
    """

    id: str
    type: Literal["function"] = "function"
    function: dict


class ChatResponse(BaseModel):
    model: str
    content: str
    reasoning_content: str = ""
    usage: Usage
    tool_calls: list[ToolCall] | None = None


class ModelRecord(BaseModel):
    id: str
    wire_id: str
    display_name: str
    short_name: str
    provider: str
    provider_display: str
    context_window: int
    input_price_per_m: float
    input_price_per_m_cached: float
    output_price_per_m: float
    input_price_per_m_high: float | None = None
    output_price_per_m_high: float | None = None
    input_tier_threshold: int | None = None
    badges: list[str]
    unsupported_params: list[str]
    supports_reasoning: bool
    supports_reasoning_toggle: bool
    supports_reasoning_effort: bool = False
    uses_responses_api: bool = False
    supports_vision: bool
    supports_file_via_extraction: bool


class ModelsResponse(BaseModel):
    models: list[ModelRecord]
