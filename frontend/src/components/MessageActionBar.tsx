// Control-panel section rendered as the last block of every assistant
// message whose turn produced a TherapyProposal. Buttons open a modal
// populated by deterministic GET /session/{sid}/... endpoints — no LLM
// in the loop, no extra sampling cost. The data comes from the same
// SessionStore + brief-corpus singleton the chat agent's drill-down
// tools (`get_full_citations`, `get_strategy_detail`) already read.

import { useEffect, useState, type ReactNode } from "react";
import { BookOpen, FileText, ListOrdered, Loader2 } from "lucide-react";
import type {
  ChatPipelineSummary,
  CitationsList,
  SourceBrief,
  SourceBriefsList,
  SourceBriefSummary,
  StrategyDetail,
} from "../types/api";
import {
  fetchSessionCitations,
  fetchSessionSourceBrief,
  fetchSessionSourceBriefs,
  fetchSessionStrategy,
} from "../services/sessionDrillApi";
import { Modal } from "./Modal";
import { MarkdownRenderer } from "./ui/MarkdownRenderer";

const STRATEGY_LABELS: Record<string, string> = {
  nhej: "NHEJ details",
  hdr: "HDR details",
  base_editing: "Base editing details",
  prime_editing: "Prime editing details",
  rna_editing: "RNA editing details",
};

type ModalKind =
  | { kind: "closed" }
  | { kind: "citations" }
  | { kind: "strategy"; strategyKind: string; label: string }
  | { kind: "source-briefs-list" }
  | { kind: "source-brief"; documentId: string; label: string };

interface MessageActionBarProps {
  sessionId: string;
  pipelineSummary: ChatPipelineSummary;
}

export function MessageActionBar({
  sessionId,
  pipelineSummary,
}: MessageActionBarProps) {
  const [modal, setModal] = useState<ModalKind>({ kind: "closed" });

  if (pipelineSummary.kind !== "therapy_proposal") return null;

  const viableStrategies = pipelineSummary.candidate_strategies.filter(
    (s) => !s.failed,
  );
  const close = () => setModal({ kind: "closed" });

  return (
    <div className="mt-6 pt-4 border-t border-[var(--border-subtle)]">
      <div className="text-xs uppercase tracking-wider font-semibold text-[var(--text-tertiary)] mb-3">
        Explore further
      </div>
      <div className="space-y-2">
        <ActionRow icon={<ListOrdered className="w-3.5 h-3.5" />}>
          <ActionPill onClick={() => setModal({ kind: "citations" })}>
            Full citations
          </ActionPill>
        </ActionRow>
        {viableStrategies.length > 0 && (
          <ActionRow icon={<FileText className="w-3.5 h-3.5" />}>
            {viableStrategies.map((s) => {
              const label = STRATEGY_LABELS[s.strategy] ?? `${s.strategy} details`;
              return (
                <ActionPill
                  key={s.strategy}
                  onClick={() =>
                    setModal({
                      kind: "strategy",
                      strategyKind: s.strategy,
                      label,
                    })
                  }
                >
                  {label}
                </ActionPill>
              );
            })}
          </ActionRow>
        )}
        <ActionRow icon={<BookOpen className="w-3.5 h-3.5" />}>
          <ActionPill onClick={() => setModal({ kind: "source-briefs-list" })}>
            Source briefs
          </ActionPill>
        </ActionRow>
      </div>

      {/* Citations modal */}
      <Modal
        open={modal.kind === "citations"}
        onClose={close}
        title="Full citations"
        subtitle={
          pipelineSummary.total_citation_count
            ? `${pipelineSummary.total_citation_count} cited units across the pipeline's sources`
            : undefined
        }
        size="xl"
      >
        {modal.kind === "citations" && (
          <CitationsContent sessionId={sessionId} />
        )}
      </Modal>

      {/* Strategy detail modal */}
      <Modal
        open={modal.kind === "strategy"}
        onClose={close}
        title={modal.kind === "strategy" ? modal.label : ""}
        subtitle={
          modal.kind === "strategy"
            ? "Full guide list, off-targets, delivery + clinical context"
            : undefined
        }
        size="xl"
      >
        {modal.kind === "strategy" && (
          <StrategyContent
            sessionId={sessionId}
            strategyKind={modal.strategyKind}
          />
        )}
      </Modal>

      {/* Source briefs list modal */}
      <Modal
        open={modal.kind === "source-briefs-list"}
        onClose={close}
        title="Source briefs"
        subtitle="Click any paper to view its full brief"
        size="lg"
      >
        {modal.kind === "source-briefs-list" && (
          <SourceBriefsListContent
            sessionId={sessionId}
            onSelect={(brief) =>
              setModal({
                kind: "source-brief",
                documentId: brief.document_id,
                label:
                  brief.title ??
                  briefShortLabel(brief) ??
                  brief.document_id,
              })
            }
          />
        )}
      </Modal>

      {/* One source brief modal */}
      <Modal
        open={modal.kind === "source-brief"}
        onClose={close}
        title={modal.kind === "source-brief" ? modal.label : ""}
        subtitle={
          modal.kind === "source-brief" ? "Derivative source brief" : undefined
        }
        size="xl"
      >
        {modal.kind === "source-brief" && (
          <SourceBriefContent
            sessionId={sessionId}
            documentId={modal.documentId}
          />
        )}
      </Modal>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Layout primitives
// ---------------------------------------------------------------------------

function ActionRow({
  icon,
  children,
}: {
  icon: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className="flex items-center gap-2 flex-wrap">
      <span className="text-[var(--text-tertiary)] flex-none">{icon}</span>
      <div className="flex flex-wrap gap-2">{children}</div>
    </div>
  );
}

function ActionPill({
  children,
  onClick,
}: {
  children: ReactNode;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="px-3 py-1.5 rounded-full border border-[var(--border-default)] text-xs font-medium text-[var(--text-secondary)] bg-[var(--bg-tertiary)]/40 hover:bg-[var(--bg-tertiary)] hover:border-[var(--border-strong)] hover:text-[var(--text-primary)] focus-ring transition-colors"
    >
      {children}
    </button>
  );
}

// ---------------------------------------------------------------------------
// Async-resource hook (mini, not worth a react-query dep)
// ---------------------------------------------------------------------------

type AsyncState<T> =
  | { status: "loading" }
  | { status: "ok"; data: T }
  | { status: "error"; error: string };

function useAsyncResource<T>(
  loader: () => Promise<T>,
  depKey: string,
): AsyncState<T> {
  const [state, setState] = useState<AsyncState<T>>({ status: "loading" });
  useEffect(() => {
    let cancelled = false;
    setState({ status: "loading" });
    loader()
      .then((data) => {
        if (!cancelled) setState({ status: "ok", data });
      })
      .catch((err) => {
        if (!cancelled)
          setState({ status: "error", error: (err as Error).message });
      });
    return () => {
      cancelled = true;
    };
    // depKey captures all upstream identifying inputs; loader is a closure
    // captured at call-time which re-renders along with depKey.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [depKey]);
  return state;
}

// ---------------------------------------------------------------------------
// Modal body components
// ---------------------------------------------------------------------------

function CitationsContent({ sessionId }: { sessionId: string }) {
  const state = useAsyncResource<CitationsList>(
    () => fetchSessionCitations(sessionId),
    `citations-${sessionId}`,
  );
  if (state.status === "loading") return <LoadingState />;
  if (state.status === "error") return <ErrorState error={state.error} />;
  const { data } = state;
  if (!data.available) {
    return (
      <p className="text-sm text-[var(--text-secondary)]">
        {data.note ?? "No citations available."}
      </p>
    );
  }
  if (data.rendered_markdown) {
    return <MarkdownRenderer content={data.rendered_markdown} />;
  }
  return (
    <div className="space-y-4 text-sm">
      {data.citations_by_document.map((doc) => (
        <div key={doc.document_id}>
          <div className="font-semibold text-[var(--md-accent)] mb-1">
            {doc.formal_header ?? doc.document_id}
          </div>
          <ul className="list-disc pl-5 space-y-0.5 text-[var(--text-secondary)]">
            {doc.snippets.map((s, i) => (
              <li key={i}>
                {s.page != null && (
                  <span className="text-[var(--text-tertiary)] mr-1">
                    p. {s.page} —
                  </span>
                )}
                {s.snippet ?? "(no snippet)"}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

function StrategyContent({
  sessionId,
  strategyKind,
}: {
  sessionId: string;
  strategyKind: string;
}) {
  const state = useAsyncResource<StrategyDetail>(
    () => fetchSessionStrategy(sessionId, strategyKind),
    `strategy-${sessionId}-${strategyKind}`,
  );
  if (state.status === "loading") return <LoadingState />;
  if (state.status === "error") return <ErrorState error={state.error} />;
  const { data } = state;
  if (!data.available) {
    return (
      <p className="text-sm text-[var(--text-secondary)]">
        {data.note ?? "Strategy not available."}
      </p>
    );
  }
  return <StrategyDetailBody detail={data} />;
}

function StrategyDetailBody({ detail }: { detail: StrategyDetail }) {
  const guides = detail.candidate_guides;
  const rationale = detail.comparative_ranking_rationale;
  const notes = detail.notes;
  return (
    <div className="space-y-5 text-sm">
      <div className="flex flex-wrap gap-2 items-center">
        {detail.cas_variant && (
          <span className="badge badge-accent font-mono">{detail.cas_variant}</span>
        )}
        <span className="text-xs text-[var(--text-tertiary)]">
          {guides.length} candidate guide{guides.length === 1 ? "" : "s"}
        </span>
      </div>
      {rationale && (
        <div>
          <div className="text-xs uppercase tracking-wider font-semibold text-[var(--text-tertiary)] mb-1">
            Comparative ranking rationale
          </div>
          <p className="text-[var(--text-secondary)] leading-relaxed">{rationale}</p>
        </div>
      )}
      {notes && (
        <div>
          <div className="text-xs uppercase tracking-wider font-semibold text-[var(--text-tertiary)] mb-1">
            Notes
          </div>
          <p className="text-[var(--text-secondary)] leading-relaxed whitespace-pre-wrap">
            {notes}
          </p>
        </div>
      )}
      {guides.length > 0 && (
        <div>
          <div className="text-xs uppercase tracking-wider font-semibold text-[var(--text-tertiary)] mb-2">
            Candidate guides
          </div>
          <div className="space-y-2">
            {guides.map((g, i) => (
              <GuideRow key={i} guide={g} />
            ))}
          </div>
        </div>
      )}
      <AssessmentBlock
        label="Delivery assessment"
        value={detail.delivery_assessment}
      />
      <AssessmentBlock
        label="Clinical-pipeline assessment"
        value={detail.clinical_pipeline_assessment}
      />
    </div>
  );
}

function GuideRow({ guide }: { guide: Record<string, unknown> }) {
  const spacer = pickString(guide, "spacer");
  const pam = pickString(guide, "pam");
  const onTarget = pickNumber(guide, "on_target_score_primary");
  const offTargets = guide.predicted_off_targets;
  const nOff = Array.isArray(offTargets) ? offTargets.length : 0;
  const notes = pickString(guide, "notes");
  return (
    <div className="rounded-xl border border-[var(--border-subtle)] p-3 bg-[var(--bg-tertiary)]/40">
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs">
        <div>
          <span className="text-[var(--text-tertiary)] mr-1">spacer</span>
          <span className="font-mono text-[var(--text-primary)]">
            {spacer ?? "—"}
          </span>
        </div>
        <div>
          <span className="text-[var(--text-tertiary)] mr-1">PAM</span>
          <span className="font-mono text-[var(--text-primary)]">
            {pam ?? "—"}
          </span>
        </div>
        <div>
          <span className="text-[var(--text-tertiary)] mr-1">on-target</span>
          <span className="text-[var(--text-primary)]">
            {onTarget != null ? onTarget.toFixed(3) : "n/a"}
          </span>
        </div>
        <div>
          <span className="text-[var(--text-tertiary)] mr-1">off-targets</span>
          <span className="text-[var(--text-primary)]">{nOff}</span>
        </div>
      </div>
      {notes && (
        <p className="mt-2 text-xs text-[var(--text-secondary)] leading-relaxed">
          {notes}
        </p>
      )}
    </div>
  );
}

function AssessmentBlock({
  label,
  value,
}: {
  label: string;
  value: Record<string, unknown> | null;
}) {
  if (!value) return null;
  return (
    <div>
      <div className="text-xs uppercase tracking-wider font-semibold text-[var(--text-tertiary)] mb-1">
        {label}
      </div>
      <pre className="code-block text-xs scrollbar-thin max-h-64 overflow-auto">
        {JSON.stringify(value, null, 2)}
      </pre>
    </div>
  );
}

function SourceBriefsListContent({
  sessionId,
  onSelect,
}: {
  sessionId: string;
  onSelect: (brief: SourceBriefSummary) => void;
}) {
  const state = useAsyncResource<SourceBriefsList>(
    () => fetchSessionSourceBriefs(sessionId),
    `source-briefs-${sessionId}`,
  );
  if (state.status === "loading") return <LoadingState />;
  if (state.status === "error") return <ErrorState error={state.error} />;
  const briefs = state.data.briefs;
  if (briefs.length === 0) {
    return (
      <p className="text-sm text-[var(--text-secondary)]">
        No source briefs cited by this run.
      </p>
    );
  }
  return (
    <ul className="space-y-2">
      {briefs.map((b) => {
        const disabled = !b.in_corpus;
        return (
          <li key={b.document_id}>
            <button
              type="button"
              disabled={disabled}
              onClick={() => onSelect(b)}
              className="w-full text-left px-4 py-3 rounded-xl border border-[var(--border-subtle)] hover:border-[var(--border-strong)] hover:bg-[var(--bg-tertiary)] focus-ring transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <div className="text-sm font-semibold text-[var(--text-primary)] leading-snug">
                {b.title ?? b.document_id}
              </div>
              <div className="mt-1 text-xs text-[var(--text-tertiary)]">
                {briefMetaLine(b)}
              </div>
              {disabled && (
                <div className="mt-1 text-xs text-[var(--accent-warning)]">
                  Brief not loaded in this build's corpus.
                </div>
              )}
            </button>
          </li>
        );
      })}
    </ul>
  );
}

function SourceBriefContent({
  sessionId,
  documentId,
}: {
  sessionId: string;
  documentId: string;
}) {
  const state = useAsyncResource<SourceBrief>(
    () => fetchSessionSourceBrief(sessionId, documentId),
    `source-brief-${sessionId}-${documentId}`,
  );
  if (state.status === "loading") return <LoadingState />;
  if (state.status === "error") return <ErrorState error={state.error} />;
  const { data } = state;
  return (
    <div className="space-y-4 text-sm">
      <div className="rounded-xl border border-[var(--border-subtle)] p-3 bg-[var(--bg-tertiary)]/40 text-xs">
        {data.formal_header ? (
          <div className="text-[var(--text-primary)] leading-relaxed">
            {data.formal_header}
          </div>
        ) : (
          <div className="text-[var(--text-secondary)]">
            {briefMetaLine({
              document_id: data.document_id,
              formal_header: null,
              title: data.title,
              year: data.year,
              authors: data.authors,
              venue: data.venue,
              doi: data.doi,
              subsystem: data.subsystem,
              in_corpus: true,
            })}
          </div>
        )}
        {data.doi && (
          <div className="mt-1 text-[var(--text-tertiary)]">
            DOI:{" "}
            <a
              href={`https://doi.org/${data.doi}`}
              target="_blank"
              rel="noopener noreferrer"
              className="text-[var(--md-accent)] hover:underline"
            >
              {data.doi}
            </a>
          </div>
        )}
      </div>
      <MarkdownRenderer content={data.body_markdown} />
    </div>
  );
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function LoadingState() {
  return (
    <div className="flex items-center gap-2 text-sm text-[var(--text-tertiary)] py-6">
      <Loader2 className="w-4 h-4 animate-spin" />
      Loading…
    </div>
  );
}

function ErrorState({ error }: { error: string }) {
  return (
    <div className="text-sm text-[var(--accent-error)] py-2">
      <div className="font-semibold mb-1">Couldn't load this content</div>
      <div className="text-xs opacity-80">{error}</div>
    </div>
  );
}

function briefShortLabel(b: SourceBriefSummary): string | null {
  if (b.authors.length > 0 && b.year) {
    return `${shortAuthors(b.authors)} ${b.year}`;
  }
  return null;
}

function shortAuthors(authors: string[]): string {
  if (authors.length === 0) return "";
  const first = authors[0].split(",")[0].trim();
  return authors.length > 1 ? `${first} et al.` : first;
}

function briefMetaLine(b: SourceBriefSummary): string {
  const parts: string[] = [];
  if (b.authors.length > 0) parts.push(shortAuthors(b.authors));
  if (b.year) parts.push(String(b.year));
  if (b.venue) parts.push(b.venue);
  if (b.subsystem) parts.push(b.subsystem.replace("-", " "));
  return parts.join(" · ");
}

function pickString(obj: Record<string, unknown>, key: string): string | null {
  const v = obj[key];
  return typeof v === "string" ? v : null;
}

function pickNumber(obj: Record<string, unknown>, key: string): number | null {
  const v = obj[key];
  return typeof v === "number" ? v : null;
}

export function shouldRenderActionBar(
  summary: ChatPipelineSummary | null,
): boolean {
  return summary != null && summary.kind === "therapy_proposal";
}
