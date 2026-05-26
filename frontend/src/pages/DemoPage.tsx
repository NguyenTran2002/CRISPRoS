import { useEffect, useRef, useState, type FormEvent } from "react";
import { Send, Square } from "lucide-react";
import { useChat } from "../contexts/ChatContext";
import { Header } from "../components/Header";
import { FloatingChips } from "../components/hero/FloatingChips";
import { Button } from "../components/ui/Button";
import { Input } from "../components/ui/Input";
import { PipelineStepCard } from "../components/PipelineStepCard";
import { MarkdownRenderer } from "../components/ui/MarkdownRenderer";
import { CitationsSection } from "../components/CitationsSection";
import { StrategyDetailCard } from "../components/StrategyDetailCard";
import {
  MessageActionBar,
  shouldRenderActionBar,
} from "../components/MessageActionBar";
import type { DemoChip } from "../data/demoChips";

export default function DemoPage() {
  const { state, handleSubmit } = useChat();
  const [input, setInput] = useState("");
  const [pendingReplayDir, setPendingReplayDir] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [state.messages.length, state.activeCards.length, state.isStreaming]);

  function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!input.trim() || state.isStreaming) return;
    // Typed messages always go live — only chip clicks use the cached path.
    handleSubmit(input, { replaySessionDir: pendingReplayDir });
    setInput("");
    setPendingReplayDir(null);
  }

  function onChipSelect(chip: DemoChip) {
    if (state.isStreaming) return;
    setInput("");
    setPendingReplayDir(null);
    handleSubmit(chip.query, {
      replaySessionDir: chip.replaySessionDir,
      cachedCaseId: chip.cachedCaseId,
    });
  }

  const hasConversation = state.messages.length > 0 || state.activeCards.length > 0;

  return (
    <div className="min-h-screen flex flex-col bg-noise">
      <Header />
      <main className="flex-1 flex flex-col">
        {!hasConversation ? (
          <HeroBlock onChipSelect={onChipSelect} disabled={state.isStreaming} />
        ) : (
          <ConversationView endRef={endRef} />
        )}
        <ChatInputBar
          input={input}
          setInput={setInput}
          isStreaming={state.isStreaming}
          onSubmit={onSubmit}
          replayDir={pendingReplayDir}
        />
      </main>
    </div>
  );
}

function HeroBlock({
  onChipSelect,
  disabled,
}: {
  onChipSelect: (chip: DemoChip) => void;
  disabled: boolean;
}) {
  return (
    <section className="flex-1 flex flex-col items-center justify-center px-4 sm:px-6 py-16">
      <div className="w-full max-w-4xl mx-auto text-center mb-10 animate-fade-in-up">
        <h1 className="text-display-hero text-gradient mb-3">
          Design CRISPR therapies, in conversation.
        </h1>
        <p className="text-lg text-[var(--text-secondary)] max-w-3xl mx-auto">
          A 7-phase reasoning pipeline that resolves variants, designs guides,
          checks delivery + clinical context, and cites papers.
        </p>
      </div>
      <FloatingChips onSelect={onChipSelect} disabled={disabled} />
      <div className="mt-6 text-xs text-[var(--text-tertiary)] text-center">
        Tap a card or type a question. Pipeline cases replay from canonical
        recordings; educational questions run live.
      </div>
    </section>
  );
}

function ConversationView({
  endRef,
}: {
  endRef: React.MutableRefObject<HTMLDivElement | null>;
}) {
  const { state } = useChat();
  return (
    <section className="flex-1 overflow-y-auto scrollbar-thin">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-6 pb-24">
        {state.messages.map((m, idx) => {
          if (m.kind === "user") {
            return (
              <div key={idx} className="flex justify-end">
                <div className="max-w-[70%] rounded-2xl px-4 py-2.5 bg-gradient-to-br from-[var(--accent-tertiary)] to-[var(--accent-primary)] text-[var(--text-inverse)] font-medium shadow-[var(--shadow-md)]">
                  {m.content}
                </div>
              </div>
            );
          }
          if (m.kind === "error") {
            return (
              <div
                key={idx}
                className="rounded-2xl border p-4 text-sm"
                style={{
                  background: "var(--accent-error-glow)",
                  borderColor: "rgba(248,113,113,0.30)",
                  color: "var(--accent-error)",
                }}
              >
                {m.message}
              </div>
            );
          }
          return (
            <div key={idx} className="space-y-3">
              {m.cards.length > 0 && (
                <div className="space-y-2">
                  {m.cards.map((c) => (
                    <PipelineStepCard key={c.id} card={c} />
                  ))}
                </div>
              )}
              <div className="rounded-2xl glass border border-[var(--border-default)] p-5">
                <MarkdownRenderer content={m.text || "(no reply)"} />
                {m.pipeline_summary &&
                  m.pipeline_summary.kind === "therapy_proposal" &&
                  m.pipeline_summary.candidate_strategies.length > 0 && (
                    <div className="mt-5 space-y-3">
                      <div className="text-xs uppercase tracking-wider font-semibold text-[var(--text-tertiary)]">
                        Candidate strategies
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        {m.pipeline_summary.candidate_strategies.map((s) => (
                          <StrategyDetailCard
                            key={s.strategy + (s.cas_variant ?? "")}
                            strategy={s}
                          />
                        ))}
                      </div>
                    </div>
                  )}
                {m.pipeline_summary &&
                  m.pipeline_summary.degradation_notes.length > 0 && (
                    <div className="mt-4 text-xs text-[var(--accent-warning)]">
                      <div className="font-semibold mb-1">Degradation notes</div>
                      <ul className="list-disc pl-5 space-y-0.5">
                        {m.pipeline_summary.degradation_notes.map((n, i) => (
                          <li key={i}>{n}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                {m.pipeline_summary && m.pipeline_summary.top_citations.length > 0 && (
                  <CitationsSection
                    citations={m.pipeline_summary.top_citations}
                    totalCount={m.pipeline_summary.total_citation_count}
                  />
                )}
                {shouldRenderActionBar(m.pipeline_summary) && m.session_id && (
                  <MessageActionBar
                    sessionId={m.session_id}
                    pipelineSummary={m.pipeline_summary!}
                  />
                )}
              </div>
            </div>
          );
        })}
        {state.isStreaming && state.activeCards.length > 0 && (
          <div className="space-y-2 animate-fade-in">
            {state.activeCards.map((c) => (
              <PipelineStepCard key={c.id} card={c} />
            ))}
          </div>
        )}
        {state.isStreaming && state.activeCards.length === 0 && (
          <div className="text-sm text-[var(--text-tertiary)] animate-pulse">
            Thinking…
          </div>
        )}
        <div ref={endRef} />
      </div>
    </section>
  );
}

function ChatInputBar({
  input,
  setInput,
  isStreaming,
  onSubmit,
  replayDir,
}: {
  input: string;
  setInput: (v: string) => void;
  isStreaming: boolean;
  onSubmit: (e: FormEvent<HTMLFormElement>) => void;
  replayDir: string | null;
}) {
  const { handleStop } = useChat();
  return (
    <div className="sticky bottom-0 border-t border-[var(--border-subtle)] glass-strong">
      <form
        onSubmit={onSubmit}
        className="max-w-4xl mx-auto flex items-center gap-2 px-4 sm:px-6 py-4"
      >
        <Input
          placeholder={
            isStreaming
              ? "Streaming response…"
              : replayDir
                ? "Replay queued — submit or edit the question"
                : "Ask about a therapy, design, or strategy…"
          }
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={isStreaming}
          autoFocus
        />
        {isStreaming ? (
          <Button
            type="button"
            variant="primary"
            size="md"
            onClick={handleStop}
            leftIcon={<Square className="w-4 h-4" />}
          >
            Stop
          </Button>
        ) : (
          <Button
            type="submit"
            variant="primary"
            size="md"
            disabled={!input.trim()}
            leftIcon={<Send className="w-4 h-4" />}
          >
            Send
          </Button>
        )}
      </form>
    </div>
  );
}
