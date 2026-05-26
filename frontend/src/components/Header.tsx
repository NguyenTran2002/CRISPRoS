import { Dna, RotateCcw } from "lucide-react";
import { useChat } from "../contexts/ChatContext";
import { Button } from "./ui/Button";

export function Header() {
  const { state, handleReset } = useChat();
  return (
    <header
      className="sticky top-0 z-[var(--z-sticky)] glass border-b border-[var(--border-subtle)] w-full"
      style={{ height: "var(--header-height)" }}
    >
      {/* Full-bleed bar with absolute-positioned logo (left) + controls (right).
          AskQL pattern — no max-w on the inner row, so the brand always
          hugs the viewport edge with consistent 16px / 24px gutters. */}
      <div className="relative h-full">
        <a
          href="/"
          className="absolute left-4 sm:left-6 top-1/2 -translate-y-1/2 flex items-center gap-3 focus-ring rounded-lg"
        >
          {/* Glowing DNA mark — no square box. The drop-shadow filter
              + accent-primary fill produces the green glow. */}
          <Dna
            className="w-7 h-7 text-[var(--accent-primary)]"
            style={{
              filter:
                "drop-shadow(0 0 6px var(--accent-glow-strong)) drop-shadow(0 0 12px var(--accent-glow))",
            }}
            strokeWidth={2.25}
          />
          <div>
            <div className="text-base font-bold text-[var(--text-primary)] tracking-tight leading-none">
              CRISPRoS
            </div>
            <div className="text-[0.7rem] text-[var(--text-tertiary)] leading-none mt-1">
              Agentic CRISPR therapy design
            </div>
          </div>
        </a>
        <div className="absolute right-4 sm:right-6 top-1/2 -translate-y-1/2 flex items-center gap-2">
          {state.messages.length > 0 && !state.isStreaming && (
            <Button
              variant="ghost"
              size="sm"
              leftIcon={<RotateCcw className="w-3.5 h-3.5" />}
              onClick={handleReset}
            >
              New session
            </Button>
          )}
        </div>
      </div>
    </header>
  );
}
