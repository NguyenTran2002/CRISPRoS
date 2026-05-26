"""Paper-by-paper manifest backing the brief authoring CLI.

Source of truth for paper-level metadata is `docs/papers-manifest-v1.md`;
this module mirrors that data in Python form so the CLI can iterate over
papers without parsing markdown tables. When `docs/papers-manifest-v1.md`
changes, this module must be updated by hand.

Cross-loaded papers (Pacesa 2024, Lummerstorfer 2026) are listed ONCE in
`PAPERS` under their primary subsystem and carry a `secondary_subsystem`
field; the authoring CLI produces one brief per (paper, subsystem) pair.
"""

from __future__ import annotations

from pydantic import BaseModel

from shared.schemas.source_brief import LicenseTier, Subsystem


class PaperManifest(BaseModel):
    paper_id: str
    primary_subsystem: Subsystem
    secondary_subsystem: Subsystem | None = None
    source_title: str
    source_authors: list[str]
    source_year: int
    source_venue: str
    source_doi: str | None
    license_tier: LicenseTier
    source_page_count: int  # measured in `scripts/page_counts.json` or hand-filled


def _p(**kwargs) -> PaperManifest:
    return PaperManifest(**kwargs)


# Page counts measured with pypdfium2 (see Stage 3 plan verification step).
# Source: `find papers -name '*.pdf' | xargs pypdfium2` on 2026-05-22.

PAPERS: dict[str, PaperManifest] = {
    # ---------- Strategy taxonomy (Phase 4 corpus) ----------
    "pacesa-2024-past-present-future-crispr": _p(
        paper_id="pacesa-2024-past-present-future-crispr",
        primary_subsystem=Subsystem.STRATEGY_TAXONOMY,
        secondary_subsystem=Subsystem.DELIVERY,  # cross-loaded
        source_title="Past, present, and future of CRISPR genome editing technologies",
        source_authors=["Pacesa M", "Pelea O", "Jinek M"],
        source_year=2024,
        source_venue="Cell",
        source_doi="10.1016/j.cell.2024.01.042",
        license_tier=LicenseTier.CC_BY_REDISTRIBUTABLE,
        source_page_count=25,
    ),
    "anzalone-2020-genome-editing-toolbox": _p(
        paper_id="anzalone-2020-genome-editing-toolbox",
        primary_subsystem=Subsystem.STRATEGY_TAXONOMY,
        source_title=(
            "Genome editing with CRISPR–Cas nucleases, base editors, "
            "transposases and prime editors"
        ),
        source_authors=["Anzalone AV", "Koblan LW", "Liu DR"],
        source_year=2020,
        source_venue="Nat Biotechnol",
        source_doi="10.1038/s41587-020-0561-9",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=21,
    ),
    "komor-2016-programmable-base-editing": _p(
        paper_id="komor-2016-programmable-base-editing",
        primary_subsystem=Subsystem.STRATEGY_TAXONOMY,
        source_title=(
            "Programmable editing of a target base in genomic DNA without "
            "double-stranded DNA cleavage"
        ),
        source_authors=["Komor AC", "Kim YB", "Packer MS", "Zuris JA", "Liu DR"],
        source_year=2016,
        source_venue="Nature",
        source_doi="10.1038/nature17946",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=17,
    ),
    "anzalone-2019-prime-editing-search-and-replace": _p(
        paper_id="anzalone-2019-prime-editing-search-and-replace",
        primary_subsystem=Subsystem.STRATEGY_TAXONOMY,
        source_title=(
            "Search-and-replace genome editing without double-strand "
            "breaks or donor DNA"
        ),
        source_authors=["Anzalone AV", "Randolph PB", "Davis JR"],
        source_year=2019,
        source_venue="Nature",
        source_doi="10.1038/s41586-019-1711-4",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=30,
    ),
    "newby-2021-base-editing-hsc-sickle-cell-mice": _p(
        paper_id="newby-2021-base-editing-hsc-sickle-cell-mice",
        primary_subsystem=Subsystem.STRATEGY_TAXONOMY,
        source_title=(
            "Base editing of haematopoietic stem cells rescues sickle "
            "cell disease in mice"
        ),
        source_authors=["Newby GA", "Yen JS", "Woodard KJ"],
        source_year=2021,
        source_venue="Nature",
        source_doi="10.1038/s41586-021-03609-w",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=30,
    ),
    # ---------- Delivery feasibility (Phase 6a corpus) ----------
    "raguram-2022-therapeutic-in-vivo-delivery-gene-editing": _p(
        paper_id="raguram-2022-therapeutic-in-vivo-delivery-gene-editing",
        primary_subsystem=Subsystem.DELIVERY,
        source_title="Therapeutic in vivo delivery of gene editing agents",
        source_authors=["Raguram A", "Banskota S", "Liu DR"],
        source_year=2022,
        source_venue="Cell",
        source_doi="10.1016/j.cell.2022.03.045",
        license_tier=LicenseTier.CC_BY_REDISTRIBUTABLE,
        source_page_count=22,
    ),
    "lummerstorfer-2026-non-viral-crispr-carriers": _p(
        paper_id="lummerstorfer-2026-non-viral-crispr-carriers",
        primary_subsystem=Subsystem.DELIVERY,
        secondary_subsystem=Subsystem.CLINICAL_PIPELINE,  # cross-loaded
        source_title=(
            "Non-Viral CRISPR carriers: transient delivery with lasting effects"
        ),
        source_authors=["Lummerstorfer M", "Lächelt U"],
        source_year=2026,
        source_venue="Drug Deliv",
        source_doi="10.1080/10717544.2026.2614125",
        license_tier=LicenseTier.CC_BY_REDISTRIBUTABLE,
        source_page_count=16,
    ),
    "hou-2021-lipid-nanoparticles-mrna-delivery": _p(
        paper_id="hou-2021-lipid-nanoparticles-mrna-delivery",
        primary_subsystem=Subsystem.DELIVERY,
        source_title="Lipid nanoparticles for mRNA delivery",
        source_authors=["Hou X", "Zaks T", "Langer R", "Dong Y"],
        source_year=2021,
        source_venue="Nat Rev Mater",
        source_doi="10.1038/s41578-021-00358-0",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=17,
    ),
    "wang-2024-aav-delivery-vector-gene-therapy": _p(
        paper_id="wang-2024-aav-delivery-vector-gene-therapy",
        primary_subsystem=Subsystem.DELIVERY,
        source_title=(
            "Adeno-associated virus as a delivery vector for gene therapy "
            "of human diseases"
        ),
        source_authors=["Wang JH", "Gessler DJ", "Zhan W", "Gallagher TL", "Gao G"],
        source_year=2024,
        source_venue="Signal Transduct Target Ther",
        source_doi="10.1038/s41392-024-01780-w",
        license_tier=LicenseTier.CC_BY_REDISTRIBUTABLE,
        source_page_count=33,
    ),
    "lopez-gordo-2024-aav-serotypes-capsid-variants-tropism": _p(
        paper_id="lopez-gordo-2024-aav-serotypes-capsid-variants-tropism",
        primary_subsystem=Subsystem.DELIVERY,
        source_title=(
            "Natural Adeno-Associated Virus Serotypes and Engineered "
            "Adeno-Associated Virus Capsid Variants"
        ),
        source_authors=[
            "Lopez-Gordo E",
            "Chamberlain K",
            "Riyad JM",
            "Kohlbrenner E",
            "Weber T",
        ],
        source_year=2024,
        source_venue="Viruses",
        source_doi="10.3390/v16030442",
        license_tier=LicenseTier.CC_BY_REDISTRIBUTABLE,
        source_page_count=48,
    ),
    "banskota-2022-engineered-vlps-in-vivo-delivery": _p(
        paper_id="banskota-2022-engineered-vlps-in-vivo-delivery",
        primary_subsystem=Subsystem.DELIVERY,
        source_title=(
            "Engineered virus-like particles for efficient in vivo "
            "delivery of therapeutic proteins"
        ),
        source_authors=[
            "Banskota S",
            "Raguram A",
            "Musunuru K",
            "Palczewski K",
            "Liu DR",
        ],
        source_year=2022,
        source_venue="Cell",
        source_doi="10.1016/j.cell.2021.12.021",
        license_tier=LicenseTier.CC_BY_REDISTRIBUTABLE,
        source_page_count=33,
    ),
    "wu-2026-lnp-crispr-delivery-components": _p(
        paper_id="wu-2026-lnp-crispr-delivery-components",
        primary_subsystem=Subsystem.DELIVERY,
        source_title=(
            "Lipid Nanoparticles for Delivery of CRISPR Gene Editing Components"
        ),
        source_authors=[
            "Wu Y",
            "Li R",
            "Xiao S",
            "Palanki R",
            "Yamagata H",
            "Mitchell MJ",
            "Han X",
        ],
        source_year=2026,
        source_venue="Small Methods",
        source_doi="10.1002/smtd.202401632",
        # CC-BY-NC-ND — treat as derivative-fair-use per source-use-policy §6.1.
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=24,
    ),
    # ---------- Clinical pipeline (Phase 6b corpus) ----------
    # SCD / β-hemoglobinopathy
    "frangoul-2024-exa-cel-severe-scd": _p(
        paper_id="frangoul-2024-exa-cel-severe-scd",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title="Exagamglogene Autotemcel for Severe Sickle Cell Disease",
        source_authors=["Frangoul H", "Locatelli F", "Sharma A"],
        source_year=2024,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2309676",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=14,
    ),
    "locatelli-2024-exa-cel-tdt-thalassemia": _p(
        paper_id="locatelli-2024-exa-cel-tdt-thalassemia",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "Exagamglogene Autotemcel for Transfusion-Dependent β-Thalassemia"
        ),
        source_authors=["Locatelli F", "Lang P", "Wall D"],
        source_year=2024,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2309673",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=14,
    ),
    "hanna-2026-reni-cel-cas12a-hbg-scd": _p(
        paper_id="hanna-2026-reni-cel-cas12a-hbg-scd",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "CRISPR-Cas12a Gene Editing of HBG1 and HBG2 Promoters to "
            "Treat Sickle Cell Disease"
        ),
        source_authors=[
            "Hanna R",
            "Frangoul H",
            "Pineiro L",
            "McKinney C",
            "Mapara M",
        ],
        source_year=2026,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2415550",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=11,
    ),
    "gupta-2026-risto-cel-base-editing-hbg-scd": _p(
        paper_id="gupta-2026-risto-cel-base-editing-hbg-scd",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "Base Editing of HBG1 and HBG2 Promoters for Sickle Cell Disease"
        ),
        source_authors=[
            "Gupta AO",
            "Sharma A",
            "Frangoul H",
            "Kanter J",
            "Mapara M",
        ],
        source_year=2026,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2504835",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=12,
    ),
    "sharma-2023-otq923-cas9-hbg-scd": _p(
        paper_id="sharma-2023-otq923-cas9-hbg-scd",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "CRISPR-Cas9 Editing of the HBG1 and HBG2 Promoters to Treat "
            "Sickle Cell Disease"
        ),
        source_authors=["Sharma A", "Boelens JJ", "Cancio M"],
        source_year=2023,
        source_venue="NEJM Evidence",
        source_doi="10.1056/EVIDoa2200008",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=13,
    ),
    "kanter-2022-lentiglobin-scd": _p(
        paper_id="kanter-2022-lentiglobin-scd",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "Biologic and Clinical Efficacy of LentiGlobin for Sickle Cell Disease"
        ),
        source_authors=["Kanter J", "Walters MC", "Krishnamurti L", "Tisdale JF"],
        source_year=2022,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2117175",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=12,
    ),
    # TTR / NTLA-2001 / nex-z
    "gillmore-2021-ntla-2001-attr": _p(
        paper_id="gillmore-2021-ntla-2001-attr",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title="CRISPR-Cas9 In Vivo Gene Editing for Transthyretin Amyloidosis",
        source_authors=["Gillmore JD", "Gane E", "Taubel J"],
        source_year=2021,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2107454",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=10,
    ),
    "fontana-2024-nex-z-attr-cardiomyopathy": _p(
        paper_id="fontana-2024-nex-z-attr-cardiomyopathy",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "CRISPR-Cas9 Gene Editing with Nexiguran Ziclumeran for ATTR "
            "Cardiomyopathy"
        ),
        source_authors=["Fontana M", "Solomon SD", "Kachadourian J", "Gillmore JD"],
        source_year=2024,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2412309",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=11,
    ),
    "gillmore-2025-nex-z-attrv-polyneuropathy": _p(
        paper_id="gillmore-2025-nex-z-attrv-polyneuropathy",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "Nexiguran Ziclumeran Gene Editing in Hereditary ATTR with "
            "Polyneuropathy"
        ),
        source_authors=["Gillmore JD", "Gane E", "Taubel J", "Adams D"],
        source_year=2025,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2510209",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=12,
    ),
    # NCF1 / PM359
    "gori-2026-pm359-prime-editing-p47phox-cgd": _p(
        paper_id="gori-2026-pm359-prime-editing-p47phox-cgd",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "Prime Editing for p47phox-Deficient Chronic Granulomatous Disease"
        ),
        source_authors=[
            "Gori JL",
            "Haddad E",
            "Frangoul H",
            "Kohn DB",
            "Morris EC",
        ],
        source_year=2026,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2509807",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=9,
    ),
    # CPS1 / k-abe
    "musunuru-2025-k-abe-cps1-baby-kj": _p(
        paper_id="musunuru-2025-k-abe-cps1-baby-kj",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "Patient-Specific In Vivo Gene Editing to Treat a Rare Genetic Disease"
        ),
        source_authors=[
            "Musunuru K",
            "Grandinette SA",
            "Wang X",
            "Ahrens-Nicklas RC",
        ],
        source_year=2025,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2504747",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=9,
    ),
    # KLKB1 / NTLA-2002
    "longhurst-2024-ntla-2002-klkb1-hae": _p(
        paper_id="longhurst-2024-ntla-2002-klkb1-hae",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "CRISPR-Cas9 In Vivo Gene Editing of KLKB1 for Hereditary Angioedema"
        ),
        source_authors=["Longhurst HJ", "Lindsay K", "Petersen J", "Cohn DM"],
        source_year=2024,
        source_venue="NEJM",
        source_doi="10.1056/NEJMoa2405453",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=10,
    ),
    # PCSK9 / VERVE / YOLT
    "musunuru-2021-pcsk9-base-editing-nhp": _p(
        paper_id="musunuru-2021-pcsk9-base-editing-nhp",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "In vivo CRISPR base editing of PCSK9 durably lowers cholesterol "
            "in primates"
        ),
        source_authors=[
            "Musunuru K",
            "Chadwick AC",
            "Mizoguchi T",
            "Kathiresan S",
        ],
        source_year=2021,
        source_venue="Nature",
        source_doi="10.1038/s41586-021-03534-y",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=22,
    ),
    "lee-2023-verve-101-pcsk9-nhp-mouse": _p(
        paper_id="lee-2023-verve-101-pcsk9-nhp-mouse",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "Efficacy and Safety of an Investigational Single-Course CRISPR "
            "Base-Editing Therapy Targeting PCSK9 in Nonhuman Primate and "
            "Mouse Models"
        ),
        source_authors=["Lee RG", "Mazzola AM", "Braun MC", "Khera AV"],
        source_year=2023,
        source_venue="Circulation",
        source_doi="10.1161/CIRCULATIONAHA.122.062132",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=12,
    ),
    "wan-2026-yolt-101-hefh-phase1": _p(
        paper_id="wan-2026-yolt-101-hefh-phase1",
        primary_subsystem=Subsystem.CLINICAL_PIPELINE,
        source_title=(
            "In vivo base editing gene therapy for heterozygous familial "
            "hypercholesterolemia: a phase 1 trial"
        ),
        source_authors=[
            "Wan T",
            "Tang G",
            "Lin H",
            "Lu Y",
            "Long Y",
            "Wang H",
            "Wu Q",
            "Yang Y",
            "Xia X",
        ],
        source_year=2026,
        source_venue="Nat Med",
        source_doi="10.1038/s41591-026-04254-4",
        license_tier=LicenseTier.DERIVATIVE_FAIR_USE,
        source_page_count=23,
    ),
}


def iter_brief_targets() -> list[tuple[str, "Subsystem"]]:
    """Return (paper_id, subsystem) tuples — one per brief to author.

    Cross-loaded papers produce one tuple per subsystem.
    """
    targets: list[tuple[str, Subsystem]] = []
    for paper_id, meta in PAPERS.items():
        targets.append((paper_id, meta.primary_subsystem))
        if meta.secondary_subsystem is not None:
            targets.append((paper_id, meta.secondary_subsystem))
    return targets


def find_pdf_path(paper_id: str, papers_root: str = "papers") -> str | None:
    """Return the PDF path for `paper_id`, regardless of subsystem subfolder.

    Cross-loaded papers live in only one subfolder on disk; both subsystem
    briefs read from the same PDF.
    """
    import os

    meta = PAPERS[paper_id]
    primary = os.path.join(papers_root, meta.primary_subsystem.value, f"{paper_id}.pdf")
    if os.path.exists(primary):
        return primary
    if meta.secondary_subsystem is not None:
        secondary = os.path.join(
            papers_root, meta.secondary_subsystem.value, f"{paper_id}.pdf"
        )
        if os.path.exists(secondary):
            return secondary
    return None
