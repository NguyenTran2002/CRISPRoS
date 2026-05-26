import type { SlimCitation } from "../types/api";

interface CitationsSectionProps {
  citations: SlimCitation[];
  totalCount: number;
}

export function CitationsSection({ citations, totalCount }: CitationsSectionProps) {
  if (citations.length === 0) return null;

  // Group by document_id.
  const grouped = new Map<string, SlimCitation[]>();
  for (const c of citations) {
    const key = c.document_id ?? "(unknown source)";
    const arr = grouped.get(key) ?? [];
    arr.push(c);
    grouped.set(key, arr);
  }

  return (
    <div className="mt-6 pt-4 border-t border-[var(--border-subtle)]">
      <div className="flex items-center gap-2 mb-3">
        <span className="text-xs uppercase tracking-wider font-semibold text-[var(--text-tertiary)]">
          Citations
        </span>
        <span className="text-[0.7rem] text-[var(--text-tertiary)]">
          showing {citations.length} of {totalCount}
        </span>
      </div>
      <div className="space-y-3">
        {Array.from(grouped.entries()).map(([docId, units]) => (
          <div key={docId} className="text-sm">
            <div className="font-mono text-[var(--accent-primary)] mb-1">
              {docId}
            </div>
            <div className="text-[var(--text-secondary)] text-xs space-y-0.5">
              {units.map((u, idx) => (
                <div key={`${u.unit_id}-${idx}`} className="flex gap-2">
                  {u.unit_id && (
                    <span className="font-mono text-[var(--text-tertiary)]">
                      {u.unit_id}
                    </span>
                  )}
                  {u.page != null && (
                    <span className="text-[var(--text-tertiary)]">
                      p.{u.page}
                    </span>
                  )}
                  {u.snippet && <span>{u.snippet}</span>}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
