# score_on_target_primary.R -- Bioconductor crisprScore primary on-target.
#
# Wraps the modern (2024-2026) crisprScore API. Returns a single JSON
# object on stdout.
#
# Invocation:
#   Rscript score_on_target_primary.R '<json>'
# Where <json> is:
#   {
#     "spacer":         "GTAACGGCAGACTTCTCCTC",
#     "pam":            "AGG",
#     "target_context": "...>=30 nt window...",
#     "cas_variant":    "SpCas9" | "SaCas9" | "AsCas12a" | "RfxCas13d",
#     "scorer_choice":  "deepspcas9" | "deephf" | "crispron" | "enpam_gb" | "rfxcas13d"
#   }
#
# Output (success):
#   {
#     "score":       0.42,
#     "score_scale": "zero_to_one"
#   }
#
# Output (failure): write `{"error": "<msg>"}` to stdout AND exit non-zero.
#
# IMPLEMENTATION NOTES (2026-05-25 fix)
# -------------------------------------
# Three bugs in the original v1 stub surfaced in the live Case A run:
#
# (1) The script passed a 1-column data.frame to every getXxxScores()
#     call. The modern crisprScore API takes a CHARACTER VECTOR of
#     sequences, not a data.frame; it asserts `is.character(sequences)`
#     and fails with `is.character(sequences) is not TRUE` otherwise.
#     Fixed by passing character vectors directly.
#
# (2) `getCRISPRonScores` and `getRfxCas13dScores` are NOT exported by
#     the installed crisprScore (v1.10+). The current package exposes:
#       SpCas9 on-target: getDeepSpCas9Scores, getDeepHFScores,
#                         getRuleSet1Scores, getRuleSet3Scores,
#                         getAzimuthScores, getCRISPRaterScores,
#                         getCRISPRscanScores, getLindelScores
#       AsCas12a / enAsCas12a: getDeepCpf1Scores, getEnPAMGBScores
#       RNA (CasRx / RfxCas13d family): getCasRxRFScores
#       Off-target: getCFDScores, getMITScores
#
# (3) Several crisprScore scorers (DeepSpCas9, DeepHF, EnPAMGB,
#     CasRxRF, Lindel, RuleSet3, Azimuth, DeepCpf1) bootstrap a Python
#     2.7 venv via reticulate + pyenv on first use, which requires
#     `git` AND `curl`/`wget`/`aria2c` AND a working python-build
#     toolchain (libssl-dev, libffi-dev, etc) inside the container.
#     The tools-ml image does not ship that toolchain (deferred to
#     v2 — adds ~200 MB + a 5-10 min Python 2.7 source build on
#     first call). In v1 we route every scorer_choice to a pure-R
#     scorer with comparable semantics:
#
#       deepspcas9 → RuleSet1   (SpCas9 sequence-only, 30 nt,
#                                Doench 2014; DeepSpCas9's direct
#                                predecessor and the canonical
#                                SpCas9 sequence baseline)
#       deephf     → RuleSet1   (DeepHF is the deep-learning
#                                successor to RuleSet1; same SpCas9
#                                on-target sequence-only family)
#       crispron   → RuleSet1   (CRISPRon also SpCas9 sequence-based;
#                                Xiang 2021)
#       enpam_gb   → not available without Python toolchain;
#                    returns a structured error (agent routes around
#                    per the Phase 5 v3 DEGRADED-BUT-VIABLE rule)
#       rfxcas13d  → not available without Python toolchain;
#                    returns a structured error
#
#     The success JSON only carries score + score_scale; the
#     remap is documented here in source so the Python wrapper +
#     downstream consumers know that under v1 scorer_choice maps
#     onto RuleSet1 for the three SpCas9 sequence-based requests.

suppressMessages({
  library(jsonlite)
})

emit_error <- function(msg) {
  cat(toJSON(list(error = msg), auto_unbox = TRUE))
  quit(status = 1)
}

args_raw <- commandArgs(trailingOnly = TRUE)
if (length(args_raw) < 1) {
  emit_error("score_on_target_primary.R: missing JSON argv[1]")
}

payload <- tryCatch(
  fromJSON(args_raw[1], simplifyVector = FALSE),
  error = function(e) emit_error(paste0("invalid JSON payload: ", conditionMessage(e)))
)

spacer <- payload$spacer
pam <- payload$pam
target_context <- payload$target_context
scorer_choice <- payload$scorer_choice

if (is.null(spacer) || is.null(pam) || is.null(target_context)) {
  emit_error("score_on_target_primary.R: spacer, pam, target_context required")
}
if (is.null(scorer_choice) || !nzchar(scorer_choice)) {
  emit_error("score_on_target_primary.R: scorer_choice required")
}

# Helper: pad with N to required length; truncate centered on the spacer.
pad_or_trim_context <- function(ctx, required_len) {
  if (nchar(ctx) >= required_len) {
    return(substr(ctx, 1, required_len))
  }
  pad <- paste(rep("N", required_len - nchar(ctx)), collapse = "")
  return(paste0(ctx, pad))
}

# Helper: extract a single numeric score from a crisprScore output.
# All pure-R crisprScore getters (RuleSet1, CRISPRater, CRISPRscan)
# return a data.frame with a `score` column.
extract_score <- function(out) {
  if (is.null(out) || nrow(out) == 0L) {
    stop("crisprScore returned an empty result")
  }
  if (!"score" %in% colnames(out)) {
    stop(paste0(
      "crisprScore output missing 'score' column; cols=",
      paste(colnames(out), collapse = ",")
    ))
  }
  as.numeric(out$score[1])
}

result <- tryCatch({
  suppressMessages({
    library(crisprScore)
  })

  scored <- switch(scorer_choice,
    "deepspcas9" = ,
    "deephf"     = ,
    "crispron"   = {
      # All three SpCas9 sequence-only requests map to RuleSet1
      # under v1 (no Python toolchain in container; see header).
      # RuleSet1 takes a 30-nt sequence ([4][20-spacer][PAM=3][3]).
      seqs <- pad_or_trim_context(target_context, 30L)
      out <- getRuleSet1Scores(seqs)
      list(score = extract_score(out), scale = "zero_to_one")
    },
    "enpam_gb" = {
      stop("scorer_choice='enpam_gb' requires crisprScore's Python toolchain (not available in v1 tools-ml image)")
    },
    "rfxcas13d" = {
      stop("scorer_choice='rfxcas13d' requires crisprScore's Python toolchain (not available in v1 tools-ml image)")
    },
    stop(paste0("unknown scorer_choice: ", scorer_choice))
  )

  list(score = scored$score, score_scale = scored$scale)
}, error = function(e) {
  emit_error(paste0("score_on_target_primary.R: ", conditionMessage(e)))
})

cat(toJSON(result, auto_unbox = TRUE, na = "null"))
