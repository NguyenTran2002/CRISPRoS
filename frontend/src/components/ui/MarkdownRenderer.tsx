import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";

interface MarkdownRendererProps {
  content: string;
  className?: string;
  compact?: boolean;
}

const baseComponents: Components = {
  table: ({ children }) => (
    <div className="overflow-x-auto my-4 rounded-lg border border-[var(--border-subtle)]">
      <table className="w-full border-collapse text-sm">{children}</table>
    </div>
  ),
  th: ({ children }) => (
    <th className="px-3 py-2 text-left bg-[var(--bg-elevated)] font-semibold border-b border-[var(--border-subtle)]">
      {children}
    </th>
  ),
  td: ({ children }) => (
    <td className="px-3 py-2 border-b border-[var(--border-subtle)]">
      {children}
    </td>
  ),
  a: ({ href, children }) => (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="text-[var(--md-accent)] no-underline hover:underline"
    >
      {children}
    </a>
  ),
  code: ({ className, children, ...rest }) => {
    const isInline = !className;
    if (isInline) {
      return (
        <code
          className="px-1.5 py-0.5 rounded bg-[var(--bg-elevated)] text-[var(--text-primary)] font-mono text-[0.875em]"
          {...rest}
        >
          {children}
        </code>
      );
    }
    return (
      <code className={className} {...rest}>
        {children}
      </code>
    );
  },
  pre: ({ children }) => (
    <pre className="code-block my-3 scrollbar-thin">{children}</pre>
  ),
};

const compactExtras: Components = {
  p: ({ children }) => <p className="my-1 leading-snug">{children}</p>,
  ul: ({ children }) => <ul className="my-1 pl-4 list-disc">{children}</ul>,
  ol: ({ children }) => <ol className="my-1 pl-4 list-decimal">{children}</ol>,
  li: ({ children }) => <li className="my-0.5">{children}</li>,
};

const PROSE = [
  "prose prose-invert max-w-none",
  "prose-headings:text-[var(--text-primary)]",
  "prose-headings:font-semibold",
  "prose-p:text-[var(--text-primary)]",
  "prose-strong:text-[var(--md-accent)]",
  "prose-em:text-[var(--text-primary)]",
  "prose-li:text-[var(--text-primary)]",
  "prose-blockquote:border-l-[var(--border-accent)]",
  "prose-blockquote:text-[var(--text-secondary)]",
  "prose-hr:border-[var(--border-subtle)]",
].join(" ");

export function MarkdownRenderer({ content, className = "", compact = false }: MarkdownRendererProps) {
  const components = compact
    ? { ...baseComponents, ...compactExtras }
    : baseComponents;
  return (
    <div className={`${PROSE} ${className}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[rehypeKatex]}
        components={components}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
