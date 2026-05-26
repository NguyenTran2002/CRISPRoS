"""Delivery-feasibility subsystem framing.

Reasoning questions per architecture-v2.md §3.5 delivery-feasibility reader:
tissue accessibility, delivery vehicles (LNP, AAV, VLP, electroporation
ex vivo), serotype tropism, vehicle-payload compatibility, the delivery
bottleneck per disease target.
"""

FRAMING = """\
The delivery-feasibility subsystem reasons about:

- What delivery vehicles the paper covers (LNP-mRNA, AAV serotypes,
  VLPs/eVLPs, lentiviral, lipid- or polymer-based non-viral,
  electroporation for ex vivo HSC delivery, etc.).
- Which tissues each vehicle reaches (liver via systemic LNP, retina via
  subretinal AAV, CNS, ex vivo HSC, etc.) — tissue tropism and biodistribution.
- The cargo limits and payload-vehicle compatibility (AAV ~4.7 kb cap,
  LNP RNP vs. mRNA + sgRNA, multi-AAV split-intein systems, repeat dosing
  feasibility, immunogenicity).
- The clinical maturity of each delivery approach for CRISPR therapeutics
  specifically (ex vivo edited cells, in vivo LNP-PCSK9, in vivo LNP-TTR,
  AAV-based protein delivery, etc.).

REQUIRED SECTIONS (use these as level-2 headings, in this order):

## Bibliographic
One paragraph: authors, year, venue, DOI, paper type.

## Atomic Claims
Bulleted list of atomic factual claims with citations. Examples:
- "AAV9 displays tropism for cardiac and skeletal muscle in addition to
  hepatic uptake (Table 2, p. 446)."
- "LNP MC3 elicits a single-dose 60% reduction in serum PCSK9 in
  cynomolgus macaques (Fig. 4, p. 432)."
Focus on dose-response, tropism, packaging limits, repeat-dose status,
and immune liabilities — the inputs to "can this be delivered to this
tissue at this dose without unacceptable safety risk".

## Delivery-Vehicle Reorganization
Three to six paragraphs reorganized around the decision: "given a target
tissue and payload, which vehicle?". Group the paper's content by:
- Vehicle class (LNP / AAV / VLP / non-viral / ex vivo electroporation)
- Tissue tropism / biodistribution data
- Cargo capacity and payload composition (RNP vs. mRNA vs. DNA-encoded)
- Dosing regimen and repeat-dose feasibility
- Safety and immune profile in animals or humans where reported
This is the transformatively reorganized core of the brief.

## Analytical Notes
Editorial observations, all prefixed "Editorial:". Use for cross-paper
context: "Editorial: This is the foundational PCSK9 NHP delivery study
that VERVE-101 builds on." Do NOT mix with extracted claims.
"""
