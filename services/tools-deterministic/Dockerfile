FROM python:3.13-slim

WORKDIR /app

# ---------------------------------------------------------------------------
# System dependencies for Stage-2 deterministic tools.
#
# Estimated image bloat additive on top of the Stage-1 baseline:
#   bowtie + bowtie2     ~80 MB installed (D1.1 search_off_targets_crispritz
#                                          dependency of CRISPRitz)
#   wget + bzip2 + ca-certificates  ~5 MB (bzip2 for micromamba bootstrap)
#   micromamba env (viennarna + crispritz)  ~500-700 MB
#       — viennarna: D4.3 design_epegrna_linker pegLIT RNAfold dependency
#       — crispritz: D1.1 search_off_targets_crispritz binary
#   placeholder dirs     <1 MB
#   ----
#   Real GRCh38 CRISPRitz index, if/when baked:  +~3 GB.
#       v1 ships ONLY the placeholder directory; the operator
#       mounts the real index post-deploy via a Cloud Run volume
#       (or, for the v2 alternative, mounts from a Cloud Storage
#       bucket — see docs/architecture-v2.md §4.4 hard sub-decision).
#
# ---------------------------------------------------------------------------
# Stage-2 rebuild (2026-05-24): the apt `vienna-rna` package was removed
# from current Debian Bookworm repos (discovered 2026-05-23 during Stage 6
# Phase G live validation; see docs/plans/2026-05-12-stage-2-closeout.md
# punch item #11). Both ViennaRNA and CRISPRitz are reliably available via
# the bioconda channel, so the rebuild adds a single micromamba layer that
# hosts both — replacing the Path-B placeholder CRISPRitz approach
# (closeout #3) with the real binary in the same pass.
RUN apt-get update && apt-get install -y --no-install-recommends \
        bowtie2 \
        bowtie \
        wget \
        bzip2 \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# ---------------------------------------------------------------------------
# micromamba + bioconda layer: viennarna (RNAfold for pegLIT)
# + crispritz (Pinello lab, github.com/pinellolab/CRISPRitz).
#
# Bootstrap micromamba (a tiny ~10 MB conda re-implementation), then
# install viennarna + crispritz into the base env from bioconda + the
# usual conda-forge backstop. The base env's `bin/` is added to PATH so
# `RNAfold` and `crispritz.py` are reachable from any wrapper code.
#
# Channel order matters: `bioconda` first, then `conda-forge`. Both are
# required because crispritz pulls in scientific-python deps that live
# only on conda-forge.
# MAMBA_ROOT_PREFIX = where micromamba stores envs.
# bioconda + viennarna + crispritz install to a NAMED env (`tools`) and
# that env's bin/ is APPENDED to PATH (not prepended) so the base image's
# Python 3.13 stays the default Python interpreter — the bioconda env
# ships its own Python 3.8 that we do NOT want as the system Python for
# the app's `pip install`. Only the bioconda BINARIES (RNAfold,
# crispritz.py) need to be on PATH; their Python is internal to those
# tools.
ENV MAMBA_ROOT_PREFIX=/opt/micromamba

RUN mkdir -p /opt/micromamba && \
    cd /tmp && \
    case "$(dpkg --print-architecture)" in \
        amd64) MAMBA_ARCH=linux-64 ;; \
        arm64) MAMBA_ARCH=linux-aarch64 ;; \
        *) echo "Unsupported arch: $(dpkg --print-architecture)" >&2 ; exit 1 ;; \
    esac && \
    wget -qO- "https://micro.mamba.pm/api/micromamba/${MAMBA_ARCH}/latest" \
        | tar -xj bin/micromamba && \
    mv bin/micromamba /usr/local/bin/micromamba && \
    rm -rf /tmp/bin && \
    micromamba create -y -n tools \
        -c bioconda -c conda-forge \
        viennarna \
        crispritz \
    && micromamba clean --all -y

# Bioconda packages use `#!/usr/bin/env python` shebangs which would
# resolve to the base image's Python 3.13 (no pandas/numpy) before
# finding the tools env's Python 3.8. Rewrite shebangs in the tools env
# to point at the env's own Python explicitly. Single-pass sed; idempotent.
RUN find /opt/micromamba/envs/tools/bin -maxdepth 1 -type f -name "*.py" \
        -exec sed -i '1s|^#!/usr/bin/env python$|#!/opt/micromamba/envs/tools/bin/python|' {} \;

ENV PATH=$PATH:/opt/micromamba/envs/tools/bin

# ---------------------------------------------------------------------------
# CRISPRitz GRCh38 index (operator-mountable, NOT baked).
#
# Stage-2 rebuild (2026-05-24): the real GRCh38 Bowtie2 index is ~3 GB
# of crispritz-emitted .bin files derived from a ~1 GB hg38.fa.gz
# download. Baking at build time was attempted and deferred: on the M1
# Max dev box the only viable bake path is `docker buildx --platform
# linux/amd64` under QEMU emulation (CRISPRitz's bioconda recipe is
# x86-first and the index-genome subcommand has documented aarch64
# instability), which pushes build wall to 1-2 hrs and is impractical
# for the pre-deadline development loop. Production deployment to
# Cloud Run mounts the index from a GCS bucket instead — the bake-in-
# image antipattern is also called out in docs/architecture-v2.md §4.4.
#
# The image ships:
#   * /data/grch38_index_placeholder/  -- empty marker dir; activates
#     the crispritz_client placeholder short-circuit (returns
#     {"sites": [], "notes": ["placeholder_index_active"]} for any
#     search call). Default CRISPRITZ_GENOME_INDEX points here.
#   * /data/grch38_index/  -- expected mount point for the real index.
#
# Operator procedure to wire a real index at deploy time:
#   1. Pre-bake the index OUT-OF-BAND on an amd64 host:
#        wget -q -O hg38.fa.gz \
#          https://hgdownload.soe.ucsc.edu/goldenPath/hg38/bigZips/hg38.fa.gz
#        gunzip hg38.fa.gz
#        crispritz.py index-genome hg38 hg38.fa 20
#        # → emits ./genome_library/hg38_<bMax>_... (~3 GB of .bin files)
#   2. Upload that directory to GCS / mount as a Docker volume:
#        docker run -v /host/path/genome_library:/data/grch38_index \
#                   -e CRISPRITZ_GENOME_INDEX=/data/grch38_index \
#                   ...
#   3. Verify by hitting /search_off_targets_crispritz with a small
#      payload and confirming sites > 0.
#
# Punch item docs/plans/2026-05-12-stage-2-closeout.md #5 stays open
# pending operator-side index bake.
RUN mkdir -p /data/grch38_index_placeholder && \
    echo "placeholder index — replace with real GRCh38 Bowtie2 index" \
        > /data/grch38_index_placeholder/README.md && \
    mkdir -p /data/grch38_index && \
    echo "mount point for real CRISPRitz GRCh38 index (operator-supplied)" \
        > /data/grch38_index/MOUNT_HERE.md
ENV CRISPRITZ_GENOME_INDEX=/data/grch38_index_placeholder

# ---------------------------------------------------------------------------
# CRISPRoffT (UTHealth, ccsm.uth.edu/CRISPRoffT/).
#
# License posture: per docs/resources-v1.2.md §6 #11, "academic-free
# posture". Whether the bulk download permits redistribution inside a
# container image was NOT confirmed at v1 build time, so the safe path
# is taken: ship an empty sqlite scaffold and an operator handoff
# procedure (`vendor/crispr_offt/SOURCE_COMMIT`). Uncomment the bake
# step below ONLY after the operator confirms the license.
#
# NOTE: license terms not confirmed at v1 build; uncomment after
# operator confirmation.
#
# RUN wget -O /tmp/crispr_offt_dump.tsv \
#         https://ccsm.uth.edu/CRISPRoffT/static/data/bulk.tsv && \
#     sqlite3 /data/crispr_offt.sqlite < /app/svc/vendor/crispr_offt/SCHEMA.sql && \
#     python /app/svc/vendor/crispr_offt/load.py \
#         --input /tmp/crispr_offt_dump.tsv \
#         --output /data/crispr_offt.sqlite && \
#     rm /tmp/crispr_offt_dump.tsv
ENV CRISPR_OFFT_DB_PATH=/data/crispr_offt.sqlite

# ---------------------------------------------------------------------------
# pegLIT (Sam Shen, github.com/sshen8/peglit).
#
# PyPI verification (2026-05-12): `peglit` is NOT distributed on PyPI.
# Upstream is `git clone` + `pip install -e .`. v1 takes Path B: an
# in-house minimal subset in `peglit_client.py` driven by RNAfold from
# the apt vienna-rna package above. No additional install step needed.
# (`pip install peglit` is left commented for the day pegLIT lands on
# PyPI.)
#
# RUN pip install --no-cache-dir peglit

# ---------------------------------------------------------------------------
# Python app install.
COPY pyproject.toml README.md ./
COPY shared ./shared
RUN pip install --no-cache-dir .

COPY services/tools-deterministic ./svc

WORKDIR /app/svc
EXPOSE 8002

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8002"]
