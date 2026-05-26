"""Strategy-taxonomy subsystem framing.

Reasoning questions per architecture-v2.md §3.5 strategy-taxonomy reader:
edit-strategy classification (knockout / base-edit / prime-edit / template
HDR / etc.), variant-class-to-strategy mapping, which CRISPR modality is
appropriate for which variant type.
"""

FRAMING = """\
The strategy-taxonomy subsystem reasons about:

- What CRISPR editing modalities the paper covers (knockout via Cas9 NHEJ,
  base editing, prime editing, template HDR, transposase-mediated insertion,
  RNA editing via Cas13, lentiviral, etc.).
- Which variant class each modality is appropriate for (loss-of-function
  knockouts vs. point substitutions vs. small insertions vs. large
  rearrangements vs. expression-level modulation).
- The mechanistic details that govern modality choice (PAM requirements,
  edit-window constraints, scarless vs. indel-bearing outcomes).
- Which CRISPR variant of each modality the paper proposes or uses
  (specific Cas variant, base-editor generation, prime-editor version).

REQUIRED SECTIONS (use these as level-2 headings, in this order):

## Bibliographic
One paragraph: authors, year, venue, DOI, paper type (primary research /
review / clinical / preclinical).

## Atomic Claims
Bulleted list of atomic factual claims with citations. Each bullet is one
self-contained, factual claim. Examples of well-formed bullets:
- "Adenine base editor ABE7.10 converts A•T to G•C with the editing window
  centered at protospacer positions 4–7 (Fig. 2, p. 1080)."
- "Prime editor PE3 uses a Cas9 H840A nickase fused to a reverse
  transcriptase plus a pegRNA encoding the desired edit (§Results, p. 426)."
Do NOT paraphrase abstracts. Extract claims that a downstream reasoner
needs to decide "which strategy for which variant".

## Strategy-Mapping Reorganization
Three to six paragraphs reorganized around variant-class-to-strategy
mapping. Group the paper's content by:
- Variant class addressed (point substitution / small indel / large
  rearrangement / regulatory / expression modulation)
- Modality applicable and its mechanism
- Outcome characteristics (scarless? indel? off-target profile?)
This is the transformatively reorganized core of the brief. The paper's
own narrative structure (intro / methods / results) is intentionally
discarded here.

## Analytical Notes
Bulleted list of editorial observations, all prefixed "Editorial:". Use
this section for: "Editorial: This paper is the canonical source for
prime-editing mechanism." or "Editorial: Compare to Komor 2016 for the
earlier base-editing variant." Do NOT put extracted claims here.
"""
