import type { SlimStrategy } from "../types/api";
import { CheckCircle2, XCircle } from "lucide-react";

interface StrategyDetailCardProps {
  strategy: SlimStrategy;
}

const STRATEGY_LABELS: Record<string, string> = {
  nhej: "NHEJ (disruption)",
  hdr: "HDR (precise repair)",
  base_editing: "Base editing",
  prime_editing: "Prime editing",
  rna_editing: "RNA editing",
};

export function StrategyDetailCard({ strategy }: StrategyDetailCardProps) {
  const label = STRATEGY_LABELS[strategy.strategy] ?? strategy.strategy;
  const failed = strategy.failed;
  const accent = failed ? "var(--accent-error)" : "var(--accent-primary)";
  return (
    <div
      className="rounded-2xl border p-4 bg-[var(--bg-tertiary)]"
      style={{ borderColor: failed ? "rgba(248,113,113,0.30)" : "var(--border-accent)" }}
    >
      <div className="flex items-center gap-2 mb-2">
        {failed ? (
          <XCircle className="w-4 h-4" style={{ color: accent }} />
        ) : (
          <CheckCircle2 className="w-4 h-4" style={{ color: accent }} />
        )}
        <span className="text-sm font-semibold" style={{ color: accent }}>
          {label}
        </span>
        {strategy.cas_variant && (
          <span className="badge badge-accent ml-auto font-mono">{strategy.cas_variant}</span>
        )}
      </div>
      {failed ? (
        <p className="text-sm text-[var(--text-secondary)]">
          {strategy.failure_reason ?? "Strategy failed without a stated reason."}
        </p>
      ) : (
        <>
          <div className="text-xs text-[var(--text-tertiary)] mb-2">
            {strategy.n_guides} candidate guide{strategy.n_guides === 1 ? "" : "s"}
          </div>
          {strategy.top_guide && (
            <div className="text-sm text-[var(--text-primary)] space-y-1">
              <div>
                <span className="text-[var(--text-tertiary)] text-xs mr-2">spacer</span>
                <span className="font-mono">{strategy.top_guide.spacer ?? "—"}</span>
              </div>
              <div>
                <span className="text-[var(--text-tertiary)] text-xs mr-2">PAM</span>
                <span className="font-mono">{strategy.top_guide.pam ?? "—"}</span>
              </div>
              <div className="flex gap-4 text-xs text-[var(--text-secondary)]">
                <span>
                  on-target:{" "}
                  {strategy.top_guide.on_target_score_primary != null
                    ? strategy.top_guide.on_target_score_primary.toFixed(3)
                    : "n/a"}
                </span>
                <span>off-targets: {strategy.top_guide.n_off_targets}</span>
              </div>
            </div>
          )}
        </>
      )}
      {strategy.comparative_ranking_rationale && (
        <p className="text-xs text-[var(--text-secondary)] mt-3 leading-relaxed">
          {strategy.comparative_ranking_rationale}
        </p>
      )}
    </div>
  );
}
