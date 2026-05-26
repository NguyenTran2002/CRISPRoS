FROM python:3.13-slim

WORKDIR /app

# --- R + Bioconductor (crisprVerse) ---------------------------------------
# Phase-5 design tools D2.1 / D2.2 / D5.1 reach the Bioconductor packages
# crisprDesign + crisprScore via a subprocess Rscript call (see
# services/tools-ml/r_bridge.py). R is installed alongside Python rather
# than in a separate service per docs/architecture-v2.md §8.1.
#
# Image bloat estimate (back-of-envelope, May 2026):
#   r-base + r-base-dev:                          ~0.4 GB
#   system libs for Bioconductor C deps
#     (libxml2, libcurl, libssl, libgit2, libpng,
#      libjpeg, libtiff, libfreetype, libfontconfig,
#      libharfbuzz, libfribidi, ...):              ~0.3 GB
#   Bioconductor packages
#     (crisprDesign, crisprScore, crisprBase,
#      crisprBowtie, BSgenome.Hsapiens.UCSC.hg38): ~1.2-1.5 GB
#     (BSgenome.Hsapiens.UCSC.hg38 alone is ~0.85 GB)
# Total expected bloat on top of the python:3.13-slim base + torch CPU
# wheel: ~1.5-2.0 GB. If that proves too large at deploy time the
# obvious knobs are: (a) drop BSgenome and fetch the reference from
# tools-deterministic; (b) split R into its own service.
RUN apt-get update && apt-get install -y --no-install-recommends \
        r-base \
        r-base-dev \
        libxml2-dev \
        libcurl4-openssl-dev \
        libssl-dev \
        libgit2-dev \
        libpng-dev \
        libjpeg-dev \
        libtiff-dev \
        libfreetype6-dev \
        libfontconfig1-dev \
        libharfbuzz-dev \
        libfribidi-dev \
    && rm -rf /var/lib/apt/lists/*

# Install BiocManager and the crisprVerse stack used by D2.1/D2.2/D5.1.
# `ask = FALSE` skips the interactive Bioconductor-version prompt;
# `update = FALSE` keeps the build deterministic (no implicit deps update).
RUN R -e "install.packages('BiocManager', repos='https://cloud.r-project.org')" \
    && R -e "BiocManager::install(c('crisprDesign','crisprScore','crisprBase','crisprBowtie','BSgenome.Hsapiens.UCSC.hg38'), ask=FALSE, update=FALSE)"

# NOTE (2026-05-25): crisprScore's Python-bootstrapped scorers
# (DeepSpCas9, DeepHF, EnPAMGB, CasRxRF, Lindel, RuleSet3, Azimuth,
# DeepCpf1) call reticulate::install_python on first use, which
# downloads CPython via pyenv. pyenv requires `git` + `curl`/`wget`
# + a full python-build toolchain (libssl-dev, libffi-dev, ...) plus
# a 5-10 min Python 2.7 source build on first call. v1 tools-ml does
# NOT ship that toolchain — rscripts/score_on_target_primary.R routes
# the SpCas9 sequence-only requests (deepspcas9 / deephf / crispron)
# to crisprScore::getRuleSet1Scores (pure R, same SpCas9 sequence-only
# family) and emits structured errors for enpam_gb / rfxcas13d so the
# Phase-5 agent loop can route around per the v3 DEGRADED-BUT-VIABLE
# rule. Bringing in the full Python toolchain is a v2 punch item.

COPY pyproject.toml README.md ./
COPY shared ./shared

# CPU-only PyTorch per CLAUDE.md cross-platform reproducibility — installed
# BEFORE the project install so the wheel resolution sticks (project does not
# pin torch, so pip would otherwise drag the CUDA build via a transitive on
# a fresh install). transformers brings the ESM-2 model loader.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir transformers

RUN pip install --no-cache-dir .

# ESM-2 weights are NOT pre-downloaded at build time: ~2.5 GB; lazy-load on
# first /tools/characterize_variant_effect request per CLAUDE.md healthz
# discipline.

# ---------------------------------------------------------------------------
# AlphaMissense per-amino-acid pathogenicity scores (Cheng 2023,
# 10.1126/science.adg7492).
#
# Stage-2 rebuild (2026-05-24): the full AlphaMissense table is ~5 GB
# compressed (216M missense substitutions across all canonical human
# transcripts). NOT baked into the image. Two deploy options:
#
#  (a) Mount the scores file as a volume at deploy time:
#        docker run -v /host/path/AlphaMissense_aa_substitutions.tsv.gz:/data/alphamissense_scores.tsv.gz \
#                   -e ALPHAMISSENSE_SCORES_PATH=/data/alphamissense_scores.tsv.gz \
#                   ...
#  (b) Bake a sqlite/parquet derivative for fast lookup (out of v1 scope).
#
# The image ships a tiny placeholder file at the default mount path so
# first-call doesn't crash on a missing file. The scorer detects the
# placeholder marker (`#PLACEHOLDER` first line) and emits
# `placeholder_alphamissense` in the response note list -- same pattern
# as CRISPRitz placeholder mode. Punch item docs/plans/2026-05-12-stage-2-closeout.md
# #7 (alphamissense_client) tracks the operator-side data hookup.
RUN mkdir -p /data && \
    printf '#PLACEHOLDER -- replace with real AlphaMissense_aa_substitutions.tsv.gz\n#Download from https://console.cloud.google.com/storage/browser/dm_alphamissense\n' \
        > /data/alphamissense_scores.tsv.gz.placeholder && \
    ln -s /data/alphamissense_scores.tsv.gz.placeholder /data/alphamissense_scores.tsv.gz
ENV ALPHAMISSENSE_SCORES_PATH=/data/alphamissense_scores.tsv.gz

COPY services/tools-ml ./svc

WORKDIR /app/svc
EXPOSE 8003

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8003"]
