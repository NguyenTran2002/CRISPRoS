"""Clinical-pipeline subsystem framing.

Reasoning questions per architecture-v2.md §3.5 clinical-pipeline reader:
clinical-trial status, regulatory approvals, dose, efficacy endpoints,
safety findings, program-level disambiguation across sponsors and
candidates.
"""

FRAMING = """\
The clinical-pipeline subsystem reasons about:

- Current clinical-trial status of CRISPR therapies (NCT number, phase,
  enrollment, primary endpoint, recruitment status).
- Regulatory approvals (FDA / EMA / MHRA / PMDA), approval date,
  indication, label restrictions, REMS or risk-management programs.
- Program-level disambiguation: sponsor (Vertex / CRISPR Therapeutics /
  Intellia / Verve / Beam / Editas / Prime Medicine / YolTech / etc.),
  candidate name (exa-cel/Casgevy, NTLA-2001/nex-z, VERVE-101, YOLT-101,
  PM359, reni-cel, risto-cel, k-abe, OTQ923, ...), molecular target
  (HBG1/2, BCL11A, TTR, PCSK9, KLKB1, CPS1, NCF1/p47phox, ...).
- Reported clinical outcomes (transfusion independence, percent VOC
  reduction, serum biomarker reduction, neurological-symptom progression,
  serious adverse events).
- Trial design (n, primary outcome, follow-up duration, dose levels,
  enrollment criteria such as TDT vs. NTDT vs. SCD HbSS only).

REQUIRED SECTIONS (use these as level-2 headings, in this order):

## Bibliographic
One paragraph: authors, year, venue, DOI, NCT number(s), sponsor,
candidate name, indication.

## Atomic Claims
Bulleted list of atomic factual claims with citations. Examples:
- "Exa-cel reduces severe vaso-occlusive crises to 0 per year in 28/29
  evaluable patients with at least 12 months follow-up (Fig. 2, p. 1645)."
- "Nexiguran ziclumeran achieves a median 92% reduction in serum TTR at
  day 28 across the 55-mg and 110-mg dose cohorts (Table 2, p. 6)."
Focus on: NCT identifier, phase, n, dose, primary outcome value, key
safety events, regulatory milestones, sponsor.

## Trial-Status Reorganization
Three to six paragraphs reorganized around the decision: "what is the
clinical maturity of this program right now, and what does it tell me
about this disease target?". Group by:
- Program identity (candidate name, sponsor, NCT, phase as of paper)
- Mechanism of action at the molecular level (which Cas / which target)
- Efficacy primary endpoint and observed value
- Safety profile and any serious adverse events
- Regulatory standing (approved / IND-cleared / preclinical)
- How this program disambiguates from siblings (e.g., VERVE-101 vs.
  VERVE-102 vs. YOLT-101 for PCSK9)
This is the transformatively reorganized core of the brief.

## Analytical Notes
Editorial observations, all prefixed "Editorial:". Use for: "Editorial:
This is the pivotal trial supporting FDA approval of Casgevy." or
"Editorial: Note program disambiguation — YOLT-101 (Wan 2026) is NOT
VERVE-102." Do NOT mix with extracted claims.
"""
