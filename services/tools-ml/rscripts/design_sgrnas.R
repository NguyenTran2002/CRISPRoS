# design_sgrnas.R -- Bioconductor crisprDesign sgRNA enumeration.
#
# Wraps crisprDesign::findSpacers() to enumerate sgRNA candidates for a
# given gene_symbol +/- target_region under the requested PAM and Cas
# variant. Returns a single JSON object on stdout.
#
# Invocation:
#   Rscript design_sgrnas.R '<json>'
# Where <json> is the JSON-encoded payload:
#   {
#     "gene_symbol":    "BCL11A",
#     "target_region":  "chr2:60490000-60495000"  (optional, NULL if absent),
#     "pam_pattern":    "NGG" | "NNGRRT" | "TTTV",
#     "cas_variant":    "SpCas9" | "SaCas9" | "AsCas12a"
#   }
#
# Output (success):
#   {
#     "sgrnas": [
#       {"spacer": "...", "pam": "...", "strand": "+", "chrom": "chr2",
#        "start": 60490100, "end": 60490119, "target_context": "...30nt..."},
#       ...
#     ],
#     "note": null
#   }
#
# Output (failure): write `{"error": "<msg>"}` to stdout AND exit non-zero.
#
# STUB STATUS (v1, 2026-05-12)
# ----------------------------
# This script is structurally correct (argv parsing, JSON I/O, error
# handling) but its Bioconductor call surface is best-effort: we have
# NOT been able to run a live R session against a Bioconductor install
# in the build sandbox, so the exact crisprDesign API (txdb fetch,
# CrisprNuclease selection, GRanges construction for target_region,
# column names from findSpacers()) needs to be verified against the
# published crisprDesign vignette and tightened before Stage 2 closeout.
# Until then, treat the R side as a thin sketch -- the Python wrapper
# tests mock `call_r_script` directly and never invoke this script.

suppressMessages({
  library(jsonlite)
})

emit_error <- function(msg) {
  cat(toJSON(list(error = msg), auto_unbox = TRUE))
  quit(status = 1)
}

args_raw <- commandArgs(trailingOnly = TRUE)
if (length(args_raw) < 1) {
  emit_error("design_sgrnas.R: missing JSON argv[1]")
}

payload <- tryCatch(
  fromJSON(args_raw[1], simplifyVector = FALSE),
  error = function(e) emit_error(paste0("invalid JSON payload: ", conditionMessage(e)))
)

gene_symbol <- payload$gene_symbol
target_region <- payload$target_region
pam_pattern <- payload$pam_pattern
cas_variant <- payload$cas_variant

if (is.null(gene_symbol) || !nzchar(gene_symbol)) {
  emit_error("design_sgrnas.R: gene_symbol is required")
}

# Bioconductor surface (loaded inside tryCatch so the error path stays
# structured if any package fails to load).
result <- tryCatch({
  suppressMessages({
    library(crisprDesign)
    library(crisprBase)
    library(BSgenome.Hsapiens.UCSC.hg38)
  })

  # Map cas_variant + pam_pattern to a CrisprNuclease object. crisprDesign
  # ships SpCas9, SaCas9, and AsCas12a as named CrisprNuclease objects.
  nuclease <- switch(cas_variant,
    "SpCas9" = SpCas9,
    "SaCas9" = SaCas9,
    "AsCas12a" = AsCas12a,
    emit_error(paste0("unsupported cas_variant: ", cas_variant))
  )

  bsgenome <- BSgenome.Hsapiens.UCSC.hg38

  # Build a GRanges describing the search region. If `target_region` is
  # supplied we use it directly (format: "chr:start-end"); otherwise we
  # would resolve the gene symbol to a transcript region via TxDb /
  # crisprDesign::queryTxObject(). For the v1 stub we require an explicit
  # target_region to keep the script self-contained and to dodge the
  # transcript-fetch path until the Bioconductor install is verified.
  if (is.null(target_region) || !nzchar(target_region)) {
    emit_error("design_sgrnas.R: target_region is required in v1 stub (transcript lookup deferred)")
  }

  region_match <- regmatches(
    target_region,
    regexec("^([^:]+):(\\d+)-(\\d+)$", target_region)
  )[[1]]
  if (length(region_match) != 4) {
    emit_error(paste0("malformed target_region: ", target_region))
  }
  region_gr <- GRanges(
    seqnames = region_match[2],
    ranges = IRanges(
      start = as.integer(region_match[3]),
      end = as.integer(region_match[4])
    )
  )

  # findSpacers returns a GuideSet -- a GRanges-derived object. The
  # spacer / pam / strand / chrom / start / end columns are pulled from
  # the GuideSet's metadata; `target_context` is a 30 nt window centered
  # on the protospacer (15 nt up + spacer + 15 nt down adjusted for the
  # PAM side per cas variant). We coerce to a data.frame for JSON serialization.
  guides <- findSpacers(
    x = region_gr,
    crisprNuclease = nuclease,
    bsgenome = bsgenome
  )

  if (length(guides) == 0) {
    cat(toJSON(list(sgrnas = list(), note = "no_spacers_found"), auto_unbox = TRUE))
    quit(status = 0)
  }

  # Build a 30-nt-flanked context window (15 up + protospacer+PAM + 15 down)
  # via Biostrings::getSeq on a strand-aware flanked GRanges. The legacy
  # crisprDesign call surface had a `getTargetSequence(guides, bsgenome=...,
  # n.extend=15)` helper but that symbol is not exported in current
  # crisprDesign; convertToProtospacerGRanges + resize is the documented
  # alternative.
  ps_gr <- convertToProtospacerGRanges(guides)
  context_gr <- GenomicRanges::resize(
    ps_gr,
    width = BiocGenerics::width(ps_gr) + 30L,
    fix = "center"
  )
  # Clamp to chromosome bounds to avoid getSeq() failing near telomeres.
  context_gr <- GenomicRanges::trim(context_gr)
  target_context <- as.character(BSgenome::getSeq(bsgenome, context_gr))

  gdf <- as.data.frame(guides)

  # The Bioconductor API exposes these fields; if upstream renames anything
  # this is the first place to update.
  sgrnas <- data.frame(
    spacer = as.character(spacers(guides, as.character = TRUE)),
    pam = as.character(pams(guides, as.character = TRUE)),
    strand = as.character(gdf$strand),
    chrom = as.character(gdf$seqnames),
    start = as.integer(gdf$start),
    end = as.integer(gdf$end),
    target_context = target_context,
    stringsAsFactors = FALSE
  )

  # Cap to 200 candidates server-side -- matches the Pydantic max_length
  # for DesignSgrnasOutput.sgrnas.
  if (nrow(sgrnas) > 200) {
    sgrnas <- sgrnas[seq_len(200), , drop = FALSE]
  }
  # Drop row names so toJSON does not emit `_row` keys that the Pydantic
  # `SgrnaCandidate` schema rejects under `extra="forbid"`.
  rownames(sgrnas) <- NULL

  list(sgrnas = sgrnas, note = NA)
}, error = function(e) {
  emit_error(paste0("design_sgrnas.R: ", conditionMessage(e)))
})

cat(toJSON(result, auto_unbox = TRUE, na = "null"))
