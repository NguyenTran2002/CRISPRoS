// Deterministic drill-down endpoints — see GET /session/{sid}/...
// in services/orchestrator/app.py. The chat UI's MessageActionBar
// calls these to populate the modal under "Full citations" / per-
// strategy / source-brief buttons without re-invoking the LLM.

import type {
  CitationsList,
  SourceBrief,
  SourceBriefsList,
  StrategyDetail,
} from "../types/api";

const API_URL =
  (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8080";

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { signal });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`HTTP ${res.status} ${path}: ${body}`);
  }
  return (await res.json()) as T;
}

export function fetchSessionCitations(
  sessionId: string,
  signal?: AbortSignal,
): Promise<CitationsList> {
  return getJson<CitationsList>(
    `/session/${encodeURIComponent(sessionId)}/citations`,
    signal,
  );
}

export function fetchSessionStrategy(
  sessionId: string,
  strategyKind: string,
  signal?: AbortSignal,
): Promise<StrategyDetail> {
  return getJson<StrategyDetail>(
    `/session/${encodeURIComponent(sessionId)}/strategy/${encodeURIComponent(strategyKind)}`,
    signal,
  );
}

export function fetchSessionSourceBriefs(
  sessionId: string,
  signal?: AbortSignal,
): Promise<SourceBriefsList> {
  return getJson<SourceBriefsList>(
    `/session/${encodeURIComponent(sessionId)}/source-briefs`,
    signal,
  );
}

export function fetchSessionSourceBrief(
  sessionId: string,
  documentId: string,
  signal?: AbortSignal,
): Promise<SourceBrief> {
  return getJson<SourceBrief>(
    `/session/${encodeURIComponent(sessionId)}/source-brief/${encodeURIComponent(documentId)}`,
    signal,
  );
}
