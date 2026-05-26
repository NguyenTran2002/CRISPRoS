import { motion } from "framer-motion";
import { Beaker, GraduationCap } from "lucide-react";
import { DEMO_CHIPS, type DemoChip } from "../../data/demoChips";

interface FloatingChipsProps {
  onSelect: (chip: DemoChip) => void;
  disabled?: boolean;
}

export function FloatingChips({ onSelect, disabled = false }: FloatingChipsProps) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 w-full max-w-4xl mx-auto">
      {DEMO_CHIPS.map((chip, idx) => {
        const isPipeline = chip.category === "pipeline";
        const Icon = isPipeline ? Beaker : GraduationCap;
        const accent = isPipeline
          ? "var(--accent-primary)"
          : "var(--phase-3)";
        const border = isPipeline
          ? "var(--border-accent)"
          : "rgba(129, 140, 248, 0.30)";
        const bg = isPipeline
          ? "var(--accent-glow)"
          : "rgba(129, 140, 248, 0.08)";
        return (
          <motion.button
            key={chip.id}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(chip)}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.05 * idx, duration: 0.3, ease: "easeOut" }}
            whileHover={!disabled ? { y: -2 } : undefined}
            whileTap={!disabled ? { scale: 0.98 } : undefined}
            className="text-left rounded-2xl px-4 py-3 transition-colors hover:bg-[var(--bg-elevated)] disabled:opacity-50 disabled:cursor-not-allowed focus-ring"
            style={{
              background: "var(--bg-tertiary)",
              border: `1px solid ${border}`,
            }}
          >
            <div className="flex items-start gap-2 mb-1">
              <div
                className="w-7 h-7 rounded-lg flex items-center justify-center shrink-0"
                style={{ background: bg, color: accent }}
              >
                <Icon className="w-3.5 h-3.5" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium text-[var(--text-primary)] leading-tight">
                  {chip.label}
                </div>
              </div>
            </div>
            {chip.description && (
              <div className="text-[0.7rem] text-[var(--text-tertiary)] leading-snug mt-1.5">
                {chip.description}
              </div>
            )}
          </motion.button>
        );
      })}
    </div>
  );
}
