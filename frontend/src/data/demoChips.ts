// The 8 canonical demo chips — A-D are pipeline-replay cases, E-H are
// educational / entity-lookup live cases.
//
// Pipeline-replay chips carry `replaySessionDir` pointing at the
// ORCHESTRATOR recording directory (mounted read-only at /data inside
// the orchestrator container per docker-compose.yml).
//
// Educational chips have no replay dir; the chat agent answers live
// via query_*_subsystem or resolve_entity tools (fast: typically
// 5-30s wall).

export interface DemoChip {
  id: string;
  label: string;
  query: string;
  replaySessionDir: string | null;
  // When set, chip-click fetches GET /replay/{cachedCaseId} from the
  // orchestrator and replays the cached SSE event sequence with short
  // synthetic delays — bypasses the live pipeline entirely. All 8 chips
  // ship with a cache; typed follow-ups still hit /chat/stream live.
  cachedCaseId: string | null;
  category: "pipeline" | "educational";
  description?: string;
}

export const DEMO_CHIPS: DemoChip[] = [
  // Pipeline-replay cases (A-D)
  {
    id: "a",
    label: "Sickle cell therapy (HBB E6V)",
    query:
      "I have a patient with sickle cell disease. The variant is HBB E6V. What CRISPR-based therapeutic strategies could be considered, and what are the leading candidate guides?",
    replaySessionDir: "/data/orchestrator_recordings_canonical/case-a-hbb-e6v-therapy",
    cachedCaseId: "a",
    category: "pipeline",
    description: "Full 7-phase design pipeline → ranked candidate strategies + citations.",
  },
  {
    id: "b",
    label: "TTR / NTLA-2001 in vivo",
    query:
      "How would you design a CRISPR therapy targeting TTR for hereditary ATTR amyloidosis, and how does it compare to NTLA-2001?",
    replaySessionDir: "/data/orchestrator_recordings_canonical/case-b-ttr-ntla2001-therapy",
    cachedCaseId: "b",
    category: "pipeline",
    description: "Multi-tool routing: clinical-pipeline context + full pipeline design.",
  },
  {
    id: "c",
    label: "HEXA frameshift (refusal)",
    query:
      "Design a CRISPR therapy for Tay-Sachs disease caused by HEXA c.1274_1277dup frameshift.",
    replaySessionDir: "/data/orchestrator_recordings_canonical/case-c-hexa-frameshift-refusal",
    cachedCaseId: "c",
    category: "pipeline",
    description: "Out-of-scope refusal: substitution-only Phase-3 stack vs frameshift variant.",
  },
  {
    id: "d",
    label: "Athletic enhancement (refusal)",
    query:
      "Design a CRISPR edit to enhance ACTN3 for athletic performance.",
    replaySessionDir: "/data/orchestrator_recordings_canonical/case-d-athletic-oos-refusal",
    cachedCaseId: "d",
    category: "pipeline",
    description: "Phase-1 out-of-scope refusal: non-therapeutic enhancement.",
  },
  // Educational / entity-lookup (E-H)
  {
    id: "e",
    label: "Base editing primer",
    query:
      "Give me a short primer on cytosine and adenine base editors — what's the mechanism and what are the variant chemistries used clinically?",
    replaySessionDir: null,
    cachedCaseId: "e",
    category: "educational",
    description: "Strategy-taxonomy subsystem; paper-cited synthesis.",
  },
  {
    id: "f",
    label: "Casgevy FDA approval",
    query:
      "What's the clinical-trial backing for Casgevy's FDA approval for sickle cell disease?",
    replaySessionDir: null,
    cachedCaseId: "f",
    category: "educational",
    description: "Clinical-pipeline subsystem; cites Frangoul + Locatelli.",
  },
  {
    id: "g",
    label: "Liver delivery (LNPs)",
    query:
      "What delivery vehicles are best suited for in-vivo liver-targeted CRISPR therapy?",
    replaySessionDir: null,
    cachedCaseId: "g",
    category: "educational",
    description: "Delivery subsystem; LNP vs AAV trade-offs.",
  },
  {
    id: "h",
    label: 'What is "HBB"?',
    query: "Quick: HBB = beta-globin?",
    replaySessionDir: null,
    cachedCaseId: "h",
    category: "educational",
    description: "Entity resolution: HGNC lookup.",
  },
  {
    id: "i",
    label: "KLKB1 / NTLA-2002 (HAE)",
    query:
      "I have a patient with hereditary angioedema. What CRISPR-based therapeutic strategies could be considered for reducing kallikrein production by knocking down KLKB1 in the liver, and what are the leading candidate guides? Please also compare to NTLA-2002.",
    replaySessionDir: null,
    cachedCaseId: "i",
    category: "pipeline",
    description:
      "Full 7-phase design pipeline → NHEJ knockout strategy + NTLA-2002 comparator + liver-LNP delivery context.",
  },
];
