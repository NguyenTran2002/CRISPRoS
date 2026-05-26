// TypeScript mirrors of shared/schemas/chat.py
// Kept in lockstep with the Pydantic models; if you change one, change both.

export type StrategyClass =
  | "nhej"
  | "hdr"
  | "base_editing"
  | "prime_editing"
  | "rna_editing";

export interface SlimGuide {
  spacer: string | null;
  pam: string | null;
  on_target_score_primary: number | null;
  n_off_targets: number;
}

export interface SlimStrategy {
  strategy: StrategyClass;
  cas_variant: string | null;
  n_guides: number;
  top_guide: SlimGuide | null;
  failed: boolean;
  failure_reason: string | null;
  comparative_ranking_rationale: string | null;
}

export interface SlimCitation {
  document_id: string | null;
  unit_id: string | null;
  page: number | null;
  snippet: string | null;
}

export interface ChatPipelineSummary {
  kind: "therapy_proposal" | "refusal" | "internal_error";
  candidate_strategies: SlimStrategy[];
  top_citations: SlimCitation[];
  total_citation_count: number;
  degradation_notes: string[];
  refusal_phase: number | null;
  refusal_reason_code: string | null;
  refusal_reason_detail: string | null;
  error_phase: number | null;
  error_detail: string | null;
}

export interface ChatToolCallSummary {
  name: string;
  arguments: Record<string, unknown>;
  ok: boolean;
  error: string | null;
}

export interface ChatRequest {
  message: string;
  session_id?: string | null;
  replay_session_dir?: string | null;
}

export interface ChatResponse {
  session_id: string;
  text: string;
  tool_calls: ChatToolCallSummary[];
  pipeline_summary: ChatPipelineSummary | null;
}

// ---------------------------------------------------------------------------
// Drill-down endpoint shapes — GET /session/{sid}/...
// Mirror the orchestrator responses in services/orchestrator/app.py.
// These are deterministic (no LLM in the loop); the chat UI's
// MessageActionBar wires them up under every assistant message that
// triggered a pipeline run.
// ---------------------------------------------------------------------------

export interface DocumentCitations {
  document_id: string;
  formal_header: string | null;
  snippets: Array<{
    unit_id: string;
    page: number | null;
    snippet: string | null;
  }>;
}

export interface CitationsList {
  available: boolean;
  note: string | null;
  citations: Array<Record<string, unknown>>;
  citations_by_document: DocumentCitations[];
  rendered_markdown: string | null;
}

export interface StrategyDetail {
  available: boolean;
  note: string | null;
  strategy: StrategyClass | null;
  cas_variant: string | null;
  candidate_guides: Array<Record<string, unknown>>;
  delivery_assessment: Record<string, unknown> | null;
  clinical_pipeline_assessment: Record<string, unknown> | null;
  comparative_ranking_rationale: string | null;
  notes: string | null;
  failed: boolean;
  failure_reason: string | null;
}

export interface SourceBriefSummary {
  document_id: string;
  formal_header: string | null;
  title: string | null;
  year: number | null;
  authors: string[];
  venue: string | null;
  doi: string | null;
  subsystem: string | null;
  in_corpus: boolean;
}

export interface SourceBriefsList {
  briefs: SourceBriefSummary[];
}

export interface SourceBrief {
  document_id: string;
  formal_header: string | null;
  body_markdown: string;
  title: string | null;
  year: number | null;
  authors: string[];
  venue: string | null;
  doi: string | null;
  subsystem: string | null;
}
