import { motion } from "framer-motion";
import {
  AlertCircle,
  Brain,
  ChevronDown,
  ChevronRight,
  CircleCheck,
  Cpu,
  GitFork,
  Loader2,
  Wrench,
  type LucideIcon,
} from "lucide-react";
import { useChat } from "../contexts/ChatContext";
import type { PipelineCard, CardKind } from "../reducers/chatReducer";
import { MarkdownRenderer } from "./ui/MarkdownRenderer";
import { ToolCallBox } from "./ToolCallBox";

interface KindConfig {
  icon: LucideIcon;
  accent: string; // CSS variable for accent color
  bg: string;
  border: string;
}

const KIND_CONFIG: Record<CardKind, KindConfig> = {
  reasoning: {
    icon: Brain,
    accent: "var(--chat-reasoning)",
    bg: "var(--chat-reasoning-bg)",
    border: "var(--chat-reasoning-border)",
  },
  tool_call: {
    icon: Wrench,
    accent: "var(--chat-tool)",
    bg: "var(--chat-tool-bg)",
    border: "var(--chat-tool-border)",
  },
  phase: {
    icon: Cpu,
    accent: "var(--accent-info)",
    bg: "var(--accent-info-glow)",
    border: "rgba(96, 165, 250, 0.30)",
  },
  phase5_fanout: {
    icon: GitFork,
    accent: "var(--phase-5)",
    bg: "var(--phase-5-bg)",
    border: "var(--phase-5-border)",
  },
  pipeline_terminal: {
    icon: CircleCheck,
    accent: "var(--accent-success)",
    bg: "var(--accent-success-glow)",
    border: "rgba(74, 222, 128, 0.30)",
  },
  phase_internal_error: {
    icon: AlertCircle,
    accent: "var(--accent-error)",
    bg: "var(--accent-error-glow)",
    border: "rgba(248, 113, 113, 0.30)",
  },
};

// Per-phase override for "phase" cards (so each pipeline phase gets its
// own color rather than the generic info-blue).
const PHASE_ACCENTS: Record<number, { accent: string; bg: string; border: string }> = {
  1: { accent: "var(--phase-1)", bg: "var(--phase-1-bg)", border: "var(--phase-1-border)" },
  2: { accent: "var(--phase-2)", bg: "var(--phase-2-bg)", border: "var(--phase-2-border)" },
  3: { accent: "var(--phase-3)", bg: "var(--phase-3-bg)", border: "var(--phase-3-border)" },
  4: { accent: "var(--phase-4)", bg: "var(--phase-4-bg)", border: "var(--phase-4-border)" },
  5: { accent: "var(--phase-5)", bg: "var(--phase-5-bg)", border: "var(--phase-5-border)" },
  6: { accent: "var(--phase-6)", bg: "var(--phase-6-bg)", border: "var(--phase-6-border)" },
  7: { accent: "var(--phase-7)", bg: "var(--phase-7-bg)", border: "var(--phase-7-border)" },
};

export function PipelineStepCard({ card }: { card: PipelineCard }) {
  const { toggleCard } = useChat();
  let cfg = KIND_CONFIG[card.kind];
  if (card.kind === "phase") {
    const phaseNumber = (card.data as { phaseNumber?: number }).phaseNumber;
    if (phaseNumber !== undefined && PHASE_ACCENTS[phaseNumber]) {
      cfg = { ...cfg, ...PHASE_ACCENTS[phaseNumber] };
    }
  }
  const Icon = cfg.icon;
  const isError = card.status === "error";
  const accent = isError ? "var(--accent-error)" : cfg.accent;
  const border = isError ? "rgba(248, 113, 113, 0.30)" : cfg.border;
  const bg = isError ? "var(--accent-error-glow)" : cfg.bg;

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-2xl border overflow-hidden"
      style={{ borderColor: border, background: bg }}
    >
      <button
        type="button"
        onClick={() => toggleCard(card.id)}
        className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-white/[0.03] transition-colors focus-ring"
      >
        <div
          className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0"
          style={{ background: bg, color: accent, border: `1px solid ${border}` }}
        >
          {card.status === "loading" ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : isError ? (
            <AlertCircle className="w-4 h-4" />
          ) : (
            <Icon className="w-4 h-4" />
          )}
        </div>
        <div className="flex-1 min-w-0">
          <div className="text-sm font-semibold text-[var(--text-primary)] truncate">
            {card.title}
          </div>
          {card.subtitle && (
            <div className="text-xs text-[var(--text-tertiary)] truncate">
              {card.subtitle}
            </div>
          )}
        </div>
        <div className="shrink-0 text-[var(--text-tertiary)]">
          {card.isCollapsed ? (
            <ChevronRight className="w-4 h-4" />
          ) : (
            <ChevronDown className="w-4 h-4" />
          )}
        </div>
      </button>
      {!card.isCollapsed && (
        <div className="px-4 pb-4 pt-1">
          <CardBody card={card} />
        </div>
      )}
    </motion.div>
  );
}

function CardBody({ card }: { card: PipelineCard }) {
  switch (card.kind) {
    case "reasoning": {
      const content = String((card.data as { content?: string }).content ?? "");
      return (
        <div className="text-sm text-[var(--text-secondary)]">
          <MarkdownRenderer content={content} compact />
        </div>
      );
    }
    case "tool_call": {
      const d = card.data as {
        tool_name?: string;
        arguments?: Record<string, unknown>;
        result_preview?: string | null;
        ok?: boolean | null;
        error?: string | null;
      };
      return (
        <ToolCallBox
          toolName={d.tool_name ?? "?"}
          args={d.arguments ?? {}}
          resultPreview={d.result_preview ?? null}
          ok={d.ok ?? null}
          error={d.error ?? null}
        />
      );
    }
    case "phase":
    case "phase5_fanout":
    case "pipeline_terminal":
    case "phase_internal_error":
    default:
      return (
        <pre className="code-block scrollbar-thin text-xs">
          {JSON.stringify(card.data, null, 2)}
        </pre>
      );
  }
}
