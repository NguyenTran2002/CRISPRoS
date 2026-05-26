# score_rna_on_target.R -- Bioconductor crisprScore RfxCas13d on-target.
#
# Wraps crisprScore::getRfxCas13dScores. Returns a single JSON object on
# stdout.
#
# Invocation:
#   Rscript score_rna_on_target.R '<json>'
# Where <json> is:
#   {
#     "spacer":                   "GTAACGGCAGACTTCTCCTCAA",   # 22-23 nt
#     "target_transcript_context": "...>=30 nt..."
#   }
#
# Output (success):
#   {"rfx_cas13d_score": 0.71}
#
# Output (failure): write `{"error": "<msg>"}` to stdout AND exit non-zero.
#
# STUB STATUS (v1)
# ----------------
# Structurally correct argv / JSON I/O. The exact getRfxCas13dScores
# input expectation (column name `sequence` vs `spacer`, required
# context length, output column name `score` vs `rfx_cas13d_score`)
# needs verification against the live crisprScore vignette. Python
# tests mock the bridge.

suppressMessages({
  library(jsonlite)
})

emit_error <- function(msg) {
  cat(toJSON(list(error = msg), auto_unbox = TRUE))
  quit(status = 1)
}

args_raw <- commandArgs(trailingOnly = TRUE)
if (length(args_raw) < 1) {
  emit_error("score_rna_on_target.R: missing JSON argv[1]")
}

payload <- tryCatch(
  fromJSON(args_raw[1], simplifyVector = FALSE),
  error = function(e) emit_error(paste0("invalid JSON payload: ", conditionMessage(e)))
)

spacer <- payload$spacer
context <- payload$target_transcript_context

if (is.null(spacer) || !nzchar(spacer)) {
  emit_error("score_rna_on_target.R: spacer is required")
}
if (is.null(context) || !nzchar(context)) {
  emit_error("score_rna_on_target.R: target_transcript_context is required")
}

# RfxCas13d input is the RNA context spanning the spacer; for v1 we trim
# or pad to 30 nt to match the Python schema's minimum.
pad_or_trim_context <- function(ctx, required_len) {
  if (nchar(ctx) >= required_len) {
    return(substr(ctx, 1, required_len))
  }
  pad <- paste(rep("N", required_len - nchar(ctx)), collapse = "")
  return(paste0(ctx, pad))
}

result <- tryCatch({
  suppressMessages({
    library(crisprScore)
  })

  seqs <- pad_or_trim_context(context, 30)
  df <- data.frame(sequence = seqs, stringsAsFactors = FALSE)
  out <- getRfxCas13dScores(df)
  list(rfx_cas13d_score = as.numeric(out$score[1]))
}, error = function(e) {
  emit_error(paste0("score_rna_on_target.R: ", conditionMessage(e)))
})

cat(toJSON(result, auto_unbox = TRUE, na = "null"))
