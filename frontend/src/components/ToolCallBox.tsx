interface ToolCallBoxProps {
  toolName: string;
  args: Record<string, unknown>;
  resultPreview: string | null;
  ok: boolean | null;
  error: string | null;
}

export function ToolCallBox({ toolName, args, resultPreview, ok, error }: ToolCallBoxProps) {
  return (
    <div className="space-y-2">
      <div>
        <div className="text-[0.7rem] uppercase tracking-wide text-[var(--text-tertiary)] mb-1">
          Call
        </div>
        <pre className="code-block scrollbar-thin text-xs">
{`${toolName}(${JSON.stringify(args, null, 2)})`}
        </pre>
      </div>
      {(resultPreview != null || error != null || ok != null) && (
        <div>
          <div className="text-[0.7rem] uppercase tracking-wide text-[var(--text-tertiary)] mb-1 flex items-center gap-2">
            <span>Result</span>
            {ok === true && <span className="badge badge-accent">ok</span>}
            {ok === false && <span className="badge badge-error">error</span>}
          </div>
          {error && (
            <div className="text-sm text-[var(--accent-error)] mb-2">{error}</div>
          )}
          {resultPreview && (
            <pre className="code-block scrollbar-thin text-xs max-h-64 overflow-y-auto">
              {resultPreview}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
