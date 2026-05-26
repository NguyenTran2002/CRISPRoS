"""Base source-brief extraction prompts.

Three layers:
1. `EIGHT_POINT_PREAMBLE` — verbatim copy of source-use-policy-v1.md §2 so
   the LLM internalizes our fair-use methodology before extracting.
2. `BASE_SYSTEM_PROMPT` — generic extraction instructions, output template,
   non-negotiable formatting rules (no frontmatter from the LLM; the
   pipeline owns metadata).
3. Subsystem-specific framings live in sibling modules (`strategy_taxonomy`,
   `delivery`, `clinical_pipeline`) and are concatenated at `build_prompt`.

The pinned `PROMPT_VERSION` is written into every brief's metadata so future
re-extraction can detect when prompts changed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from shared.schemas.source_brief import Subsystem

if TYPE_CHECKING:
    from scripts.briefs_manifest import PaperManifest

PROMPT_VERSION = "v3.1"


EIGHT_POINT_PREAMBLE = """\
You are extracting a derivative source brief from a scientific PDF. The
project applies the following eight-point fair-use methodology to every
brief without exception:

1. Source briefs are derivative works for academic research purposes.
2. Each brief is substantially shorter than its source (target: under 20%
   of source length).
3. Briefs are transformatively reorganized around the subsystem's
   reasoning needs, not the source's own narrative structure.
4. Atomic factual claims (mechanisms, dates, sample sizes, sequences,
   gene names, dose levels, FDA approval status) are extracted liberally
   — facts are not copyrightable.
5. Direct quotes are used sparingly — only when exact wording matters
   (specific sgRNA sequence, regulatory definition, contested claim
   where paraphrase risks distortion). Quotes are short (a phrase or
   single sentence) and always attributed.
6. Every factual claim cites the source location: section name, page
   number, figure number, or table number. A reader of the brief must
   be able to find the underlying assertion in the original.
7. Editorial commentary ("this paper is the canonical source for X" or
   "this finding contrasts with Y") is clearly separated from extraction
   of source claims, marked with a leading "Editorial:" prefix.
8. You are extracting derivative claims for academic research; you are
   NOT to reproduce large verbatim segments.
"""


BASE_SYSTEM_PROMPT_TEMPLATE = """\
{preamble}

OUTPUT FORMAT RULES (non-negotiable):

- Output ONLY markdown. No YAML, no JSON, no code fences around the whole
  document. The pipeline adds metadata frontmatter; you must not.
- Use level-2 headings (##) for the required sections listed in the
  subsystem framing below. Do not invent extra top-level sections.
- Every factual claim under "Atomic Claims" or the reorganization section
  must end with an inline citation in one of these forms:
    (p. N), (pp. N-M), (Fig. N), (Table N), (§Methods, p. N),
    (Suppl. Fig. SN), (§Results)
- Stay under {max_words} words for the entire body. Aim for roughly
  {target_words}.
- Lead "Editorial:" lines should appear only in the "Analytical Notes"
  section. Do not interleave editorial voice with extracted claims.
- Do not output "I cannot extract this paper due to copyright". The
  project's eight-point methodology, internalized above, governs your
  extraction.

PAGE-CITATION CONVENTION (non-negotiable):

Every published article has its printed journal page number visible in
the page header or footer of each rendered page image (e.g., "420 |
NATURE | VOL 533" or "RESEARCH ARTICLE … 1088"). Cite that printed
page number in every `(p. N)`, `(pp. N-M)`, `(Fig. N, p. N)` citation.

For every claim with a page citation, locate the sentence in the
rendered page images and read the printed page number directly off
that page. Do not infer page numbers from claim ordering or section
structure — read them from the visible page header/footer.

CRITICAL — figure-page anchoring trap. When a sentence references a
figure or table (e.g., "...gene conversion efficiencies of up to 20%
of total DNA sequenced (Fig. 3b)"), the figure usually sits on a
different printed page than the sentence. The page you cite is the
page where the SENTENCE lives — never the page where the figure
lives. Concretely: if the sentence "BE2 achieved 20% conversion
(Fig. 3b)" is in the last paragraph of printed page 421 and Fig. 3
is rendered on printed page 422, the correct citation is `(Fig. 3b,
p. 421)`, NOT `(Fig. 3b, p. 422)` and NOT `(p. 422)`. To get this
right, anchor on the sentence's surrounding prose in the rendered
page images and read the printed page number from the header/footer
of THAT page, ignoring the page number where the figure happens to
be printed. This trap is most common when the sentence sits at the
end of a page and the figure spans the next page — do not let the
figure's page number pull your citation forward.

When a single claim or topic spans two printed pages, cite the page
where the specific sentence or numerical value lives, not the page
where the section heading begins.

CROSS-SYSTEM ATTRIBUTION (non-negotiable):

Many CRISPR papers compare named variants within the same study (e.g.,
PE1 vs. PE2 vs. PE3 vs. PE3b; BE1 vs. BE2 vs. BE3 vs. BE4; ABE7.10 vs.
ABE8e vs. ABE8e-NRCH; SpCas9 vs. SaCas9 vs. SpRY; APOBEC1 vs. eA3A vs.
APOBEC3G). When a numerical envelope appears (efficiency %, indel %,
fold-improvement, editing-window position), it is attributed to a
**specific** named variant in the source text — not to the paper's
overall claims.

Before writing any claim of the form "<named variant> achieves <number>",
verify in the source that the number is attributed to that exact named
variant. The PE2 vs. PE3 distinction, the BE3 vs. BE4 distinction, and
the ABE7.10 vs. ABE8e distinction are recurring traps: the abstract
often gives one variant's number, body sections give another's, and the
two are easy to conflate. If you are not certain which variant a number
belongs to, attribute it to the more conservative/baseline variant and
note the uncertainty in Analytical Notes — do not guess.

SUBSYSTEM FRAMING:

{framing}
"""


def _section_words(meta: PaperManifest | None) -> tuple[int, int]:
    """Heuristic word budget from page count (≈300 words/page * 0.18)."""
    page_count = meta.source_page_count if meta is not None else None
    if page_count is None:
        return 8000, 3500
    estimate = max(1500, int(page_count * 300 * 0.18))
    return min(8000, estimate + 1500), estimate


def build_prompt(
    subsystem: Subsystem, paper_meta: PaperManifest | None = None
) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) for a single paper extraction.

    `paper_meta` is the manifest entry, used for word budgeting + the user
    prompt's bibliographic header. If None, a default budget is applied
    (useful in tests).
    """
    from shared.prompts.clinical_pipeline import (
        FRAMING as CLINICAL_FRAMING,
    )
    from shared.prompts.delivery import FRAMING as DELIVERY_FRAMING
    from shared.prompts.strategy_taxonomy import FRAMING as STRATEGY_FRAMING

    framing_map = {
        Subsystem.STRATEGY_TAXONOMY: STRATEGY_FRAMING,
        Subsystem.DELIVERY: DELIVERY_FRAMING,
        Subsystem.CLINICAL_PIPELINE: CLINICAL_FRAMING,
    }
    framing = framing_map[subsystem]
    max_words, target_words = _section_words(paper_meta)

    system = BASE_SYSTEM_PROMPT_TEMPLATE.format(
        preamble=EIGHT_POINT_PREAMBLE,
        framing=framing,
        max_words=max_words,
        target_words=target_words,
    )

    if paper_meta is not None:
        authors_str = ", ".join(paper_meta.source_authors)
        doi_line = (
            f"DOI: {paper_meta.source_doi}\n" if paper_meta.source_doi else ""
        )
        bib_header = (
            f"Paper: {paper_meta.source_title}\n"
            f"Authors: {authors_str}\n"
            f"Year: {paper_meta.source_year}\n"
            f"Venue: {paper_meta.source_venue}\n"
            f"{doi_line}"
            f"License tier: {paper_meta.license_tier.value}\n"
            f"Target subsystem: {subsystem.value}\n"
        )
    else:
        bib_header = f"Target subsystem: {subsystem.value}\n"

    user = (
        f"{bib_header}\n"
        "The attached PDF is the source paper. Extract a derivative source "
        "brief per the system instructions above. Output markdown body "
        "ONLY — no YAML, no metadata block.\n"
    )
    return system, user


BASE_SYSTEM_PROMPT = BASE_SYSTEM_PROMPT_TEMPLATE  # exported for tests
