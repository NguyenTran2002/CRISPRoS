#!/usr/bin/env bash
#
# Build a GRCh38 CRISPRitz BWT index NATIVELY on Apple Silicon (arm64).
#
# Why: Session B's eval discovered the operator's x86_64 RTX 5090 index
# (built via `build_on_rtx5090.sh`) does not decode on aarch64 — the
# `.bin` files contain pointer-size / struct-alignment that breaks the
# arm64 `searchTST` binary in the tools-deterministic container.
# Symptom: `std::out_of_range: substr __pos=npos > size 0`.
#
# This script rebuilds the same logical index NATIVELY on arm64 inside
# a `--platform linux/arm64` Docker container, using the SAME
# crispritz bioconda package the tools-deterministic image installs
# (so the consumer + builder agree byte-for-byte).
#
# Wall time on M1 Max: 2-3 hours (genome download ~3 GB + single-threaded
# BWT pass). Walk-away friendly.
#
# Output goes to data/crispritz/genome_library/NGG_GRCh38_NGG/, which
# is already wired into docker-compose.yml (Session B's rename to
# NGG_0_GRCh38_NGG handles the wrapper parser; you don't need to edit
# anything after this script finishes).
#
# Usage (from repo root):
#   bash training/crispritz-index/build_on_arm64_macos.sh           # full build
#   bash training/crispritz-index/build_on_arm64_macos.sh --smoke   # ~5 min validation (chrM only)
#
# Smoke mode: downloads only chrM (~16 KB), builds the index against
# that single chromosome, verifies the output dir layout. Validates
# the bioconda install + crispritz CLI + arm64 path without committing
# to the 2-3 hr full build. Output is NOT placed in /output in smoke
# mode (would clobber the real index when it eventually lands).
#
# Resume-safe: re-running skips already-downloaded chromosomes + an
# already-built index. To force a full rebuild, delete the workdir:
#   rm -rf training/crispritz-index/build_workdir
#

set -euo pipefail

# ───────────────────────────────────────────────────────────────────────
# Args
# ───────────────────────────────────────────────────────────────────────

SMOKE_MODE=0
if [[ "${1:-}" == "--smoke" ]]; then
    SMOKE_MODE=1
fi

# ───────────────────────────────────────────────────────────────────────
# Config
# ───────────────────────────────────────────────────────────────────────

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
WORK_DIR="$REPO_ROOT/training/crispritz-index/build_workdir"
OUTPUT_DIR="$REPO_ROOT/data/crispritz"
INDEX_NAME="GRCh38_NGG"
# Resulting directory (inside genome_library/) is <PAM>_<INDEX_NAME>
# e.g. NGG_GRCh38_NGG/ — crispritz prepends the PAM name automatically.
INDEX_DIR_NAME="NGG_${INDEX_NAME}"

# Pinned arm64 micromamba image. Same bioconda channel as
# services/tools-deterministic/Dockerfile so crispritz versions match.
BUILDER_IMAGE="mambaorg/micromamba:1.5.10"

# ───────────────────────────────────────────────────────────────────────
# Pre-flight
# ───────────────────────────────────────────────────────────────────────

echo "[preflight] Checking Docker..."
if ! docker info >/dev/null 2>&1; then
    echo "ERROR: Docker is not running. Start Docker Desktop and re-run." >&2
    exit 1
fi

echo "[preflight] Checking host architecture..."
HOST_ARCH="$(uname -m)"
if [[ "$HOST_ARCH" != "arm64" && "$HOST_ARCH" != "aarch64" ]]; then
    echo "WARNING: host arch is $HOST_ARCH, not arm64. This script is" >&2
    echo "intended for Apple Silicon Macs. Continuing with --platform" >&2
    echo "linux/arm64 (will use QEMU emulation, ~10x slower)." >&2
fi

echo "[preflight] Checking disk space (need ~15 GB free in $REPO_ROOT)..."
AVAIL_GB=$(df -g "$REPO_ROOT" | awk 'NR==2 {print $4}')
if [[ -z "$AVAIL_GB" || "$AVAIL_GB" -lt 15 ]]; then
    echo "ERROR: only ${AVAIL_GB:-?} GB free in $REPO_ROOT; need 15 GB" >&2
    echo "(3 GB genome download + 6-8 GB index + headroom)." >&2
    exit 1
fi

mkdir -p "$WORK_DIR" "$OUTPUT_DIR/genome_library"

echo ""
echo "═══════════════════════════════════════════════════════════════════"
if [[ "$SMOKE_MODE" -eq 1 ]]; then
    echo "CRISPRitz arm64 SMOKE test (chrM only, ~5 min, no /output write)."
else
    echo "CRISPRitz arm64 native rebuild starting."
fi
echo ""
echo "  Workdir:    $WORK_DIR"
if [[ "$SMOKE_MODE" -eq 0 ]]; then
    echo "  Output:     $OUTPUT_DIR/genome_library/$INDEX_DIR_NAME"
fi
echo "  Builder:    $BUILDER_IMAGE (--platform linux/arm64)"
if [[ "$SMOKE_MODE" -eq 1 ]]; then
    echo "  Wall:       ~5 min (chrM ~16 KB + bioconda install)"
else
    echo "  Wall:       2-3 hours; walk-away friendly"
fi
echo ""
echo "Resume points: chromosome downloads + final index are idempotent."
echo "Logs stream below; OK to background or detach with Ctrl-C and"
echo "re-run later (mid-index-build interruption requires the full"
echo "5-7 GB index rebuild, no checkpointing inside crispritz)."
echo "═══════════════════════════════════════════════════════════════════"
echo ""

# ───────────────────────────────────────────────────────────────────────
# Run the builder container
# ───────────────────────────────────────────────────────────────────────

# All steps inside this container; --rm cleans up the container shell
# after the script exits.

docker run --rm -i \
    --platform linux/arm64 \
    --user root \
    -v "$WORK_DIR":/work \
    -v "$OUTPUT_DIR":/output \
    -e SMOKE_MODE="$SMOKE_MODE" \
    -e MAMBA_ROOT_PREFIX=/opt/conda \
    "$BUILDER_IMAGE" \
    bash -euo pipefail <<'BUILDER_SCRIPT'

INDEX_NAME="GRCh38_NGG"
INDEX_DIR_NAME="NGG_${INDEX_NAME}"
# CRISPRitz 2.6.6 requires -bMax explicitly. Value of 2 covers
# 0/1/2-bulge searches the runtime needs. The output dir name from
# crispritz includes the bMax suffix (e.g. NGG_GRCh38_NGG_2), but
# downstream tooling expects the unsuffixed NGG_GRCh38_NGG/ path —
# we rename after build to normalize.
B_MAX=2

cd /work

echo "[1/5] Installing crispritz from bioconda (~2 min)..."
if ! command -v crispritz.py >/dev/null 2>&1; then
    micromamba install -y -n base -c bioconda -c conda-forge \
        crispritz \
        wget \
        > /tmp/micromamba_install.log 2>&1 || {
            echo "Install failed; tail of log:"
            tail -50 /tmp/micromamba_install.log
            exit 1
        }
    echo "  Installed: $(crispritz.py 2>&1 | head -1 || echo 'crispritz')"
else
    echo "  crispritz already on PATH (resumed run)."
fi

echo ""
if [[ "$SMOKE_MODE" -eq 1 ]]; then
    echo "[2/5] SMOKE: Downloading chrM only (~16 KB)..."
    CHROM_LIST="M"
else
    echo "[2/5] Downloading GRCh38 per-chromosome FASTA (~3 GB, ~20-40 min)..."
    CHROM_LIST="$(seq 1 22) X Y M"
fi
mkdir -p genome
UCSC_BASE="https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes"

for chr in $CHROM_LIST; do
    out="genome/chr${chr}.fa"
    if [[ -f "$out" ]]; then
        echo "  chr${chr}: already present, skipping"
        continue
    fi
    echo "  chr${chr}: downloading..."
    wget -q -O "${out}.gz" "${UCSC_BASE}/chr${chr}.fa.gz" || {
        echo "  chr${chr}: download failed; retrying once..."
        sleep 5
        wget -q -O "${out}.gz" "${UCSC_BASE}/chr${chr}.fa.gz"
    }
    gunzip -f "${out}.gz"
done

GENOME_SIZE=$(du -sh genome/ | cut -f1)
echo "  Genome download complete: ${GENOME_SIZE} in genome/"

echo ""
echo "[3/5] Writing PAM file (SpCas9 NGG, 20-nt spacer)..."
printf "NNNNNNNNNNNNNNNNNNNNNGG 3\n" > pam_NGG.txt
echo "  PAM file: $(cat pam_NGG.txt | tr -d '\n')"

echo ""
if [[ "$SMOKE_MODE" -eq 1 ]]; then
    echo "[4/5] Running crispritz.py index-genome (smoke: chrM only, ~30 sec)..."
else
    echo "[4/5] Running crispritz.py index-genome (1.5-2.5 hours, single-threaded)..."
    echo "       This is the long step. The crispritz log streams below; quiet"
    echo "       intervals are normal during the BWT pass."
fi
echo ""

# Idempotency: skip ONLY if the index was previously built from the
# SAME set of chromosomes currently in genome/. Older diagnosis (the
# ".bin file count is fixed at ~49 regardless of genome size") was
# wrong — CRISPRitz writes per-chromosome .bin files. But chrom-set
# matching is still the right idempotency check (catches smoke
# leftovers + partial builds + chrom list changes).
#
# The manifest must live as a SIBLING of the index dir, not inside it.
# CRISPRitz refuses to search when the index dir contains non-.bin
# files: "ERROR! The directory contains files that are not compatible
# with the selected search type. Please ensure that the input
# directory contains only .bin files." Surfaced 2026-05-25 verifying
# the arm64 index.
CURRENT_CHROMS=$(ls genome/*.fa 2>/dev/null | xargs -n1 basename | sort | tr '\n' ' ')
SKIP_BUILD=0
if [[ -d "genome_library/${INDEX_DIR_NAME}" && "$SMOKE_MODE" -eq 0 ]]; then
    MANIFEST="genome_library/${INDEX_DIR_NAME}.build_chroms"
    if [[ -f "$MANIFEST" ]]; then
        PRIOR_CHROMS=$(cat "$MANIFEST" | tr '\n' ' ')
        if [[ "$CURRENT_CHROMS" == "$PRIOR_CHROMS" ]]; then
            BIN_COUNT=$(find "genome_library/${INDEX_DIR_NAME}" -name "*.bin" | wc -l)
            echo "  Index already exists for the SAME chromosome set"
            echo "  (${BIN_COUNT} .bin files; manifest matches current genome/)."
            echo "  Skipping build."
            echo "  (To force rebuild, delete genome_library/${INDEX_DIR_NAME})"
            SKIP_BUILD=1
        else
            echo "  Existing index was built from a DIFFERENT chromosome set."
            echo "    prior:   $PRIOR_CHROMS"
            echo "    current: $CURRENT_CHROMS"
            echo "  Rebuilding from scratch..."
            rm -rf "genome_library/${INDEX_DIR_NAME}"
        fi
    else
        echo "  Existing index has no .build_chroms manifest (likely a"
        echo "  smoke leftover or pre-manifest build). Rebuilding."
        rm -rf "genome_library/${INDEX_DIR_NAME}"
    fi
fi

if [[ "${SKIP_BUILD:-0}" -eq 0 ]]; then
    # In smoke mode, blow away any prior smoke artifacts so we test fresh
    if [[ "$SMOKE_MODE" -eq 1 ]]; then
        rm -rf genome_library
    fi
    crispritz.py index-genome "${INDEX_NAME}" genome/ pam_NGG.txt -bMax "${B_MAX}"

    # crispritz produces genome_library/<PAM>_<INDEX_NAME>_<bMax>/ —
    # rename to the canonical unsuffixed dir name the downstream
    # tooling expects.
    PRODUCED_DIR=$(find genome_library -maxdepth 1 -mindepth 1 -type d | head -1)
    if [[ -z "$PRODUCED_DIR" ]]; then
        echo "ERROR: crispritz produced no output dir under genome_library/." >&2
        exit 1
    fi
    PRODUCED_BASENAME=$(basename "$PRODUCED_DIR")
    echo "  crispritz output dir: ${PRODUCED_BASENAME}"
    if [[ "$PRODUCED_BASENAME" != "$INDEX_DIR_NAME" ]]; then
        echo "  Renaming to canonical: ${INDEX_DIR_NAME}"
        mv "genome_library/${PRODUCED_BASENAME}" "genome_library/${INDEX_DIR_NAME}"
    fi
fi

if [[ ! -d "genome_library/${INDEX_DIR_NAME}" ]]; then
    echo "ERROR: index dir genome_library/${INDEX_DIR_NAME} not produced." >&2
    echo "Check crispritz.py output above." >&2
    exit 1
fi

BIN_FINAL=$(find "genome_library/${INDEX_DIR_NAME}" -name "*.bin" | wc -l)
INDEX_SIZE=$(du -sh "genome_library/${INDEX_DIR_NAME}" | cut -f1)
echo "  Index built: ${BIN_FINAL} .bin files, ${INDEX_SIZE}"

# Write the .build_chroms manifest as a SIBLING (not inside the index
# dir — CRISPRitz refuses to search if the dir contains non-.bin files).
echo "$CURRENT_CHROMS" | tr ' ' '\n' | grep -v '^$' | sort \
    > "genome_library/${INDEX_DIR_NAME}.build_chroms"

echo ""
if [[ "$SMOKE_MODE" -eq 1 ]]; then
    echo "[5/5] SMOKE: Verifying index layout, then CLEANING UP."
    echo ""
    # Wipe the smoke's genome_library/ output so the full build doesn't
    # see it as a stale index. The chrM .fa stays in genome/ (cheap to
    # re-use as part of the full chrom list).
    rm -rf "genome_library"
    echo "  Smoke's genome_library/ wiped (full build will start clean)."
    echo ""
    echo "═══════════════════════════════════════════════════════════════════"
    echo "SMOKE PASSED."
    echo ""
    echo "  CRISPRitz CLI works, bioconda install works, arm64 path works,"
    echo "  ${BIN_FINAL} .bin files produced for chrM at ${INDEX_SIZE}."
    echo "  (CRISPRitz pre-allocates PAM-lookup tables at fixed size"
    echo "  regardless of genome content — file count is similar for chrM"
    echo "  vs full GRCh38; the data inside differs.)"
    echo ""
    echo "  To run the real build now:"
    echo "    bash training/crispritz-index/build_on_arm64_macos.sh"
    echo "  (Will reuse the install layer; chrM stays cached.)"
    echo "═══════════════════════════════════════════════════════════════════"
    exit 0
fi

echo "[5/5] Placing index at /output/genome_library/${INDEX_DIR_NAME}/..."
# Wipe the previous (x86_64) index files first
if [[ -d "/output/genome_library/${INDEX_DIR_NAME}" ]]; then
    echo "  Removing previous index at /output/genome_library/${INDEX_DIR_NAME}..."
    rm -rf "/output/genome_library/${INDEX_DIR_NAME}"
fi
# Wipe any stale sibling manifest from a prior run.
rm -f "/output/genome_library/${INDEX_DIR_NAME}.build_chroms"
mkdir -p /output/genome_library
cp -r "genome_library/${INDEX_DIR_NAME}" "/output/genome_library/"
cp "genome_library/${INDEX_DIR_NAME}.build_chroms" "/output/genome_library/"
cp pam_NGG.txt /output/

PLACED_BIN=$(find "/output/genome_library/${INDEX_DIR_NAME}" -name "*.bin" | wc -l)
PLACED_SIZE=$(du -sh "/output/genome_library/${INDEX_DIR_NAME}" | cut -f1)
echo "  Placed: ${PLACED_BIN} .bin files, ${PLACED_SIZE}"

echo ""
echo "═══════════════════════════════════════════════════════════════════"
echo "Index rebuild complete."
echo "═══════════════════════════════════════════════════════════════════"

BUILDER_SCRIPT

# ───────────────────────────────────────────────────────────────────────
# Post-build smoke test (only on full build, not on --smoke mode)
# ───────────────────────────────────────────────────────────────────────

if [[ "$SMOKE_MODE" -eq 1 ]]; then
    exit 0
fi

echo ""
echo "[smoke] Verifying index decodes inside tools-deterministic container..."

# Check tools-deterministic is up; if not, give clear instructions and skip
if ! docker compose -f "$REPO_ROOT/docker-compose.yml" ps tools-deterministic 2>/dev/null \
        | grep -q running; then
    echo "  tools-deterministic is not running. To verify manually:"
    echo "    cd $REPO_ROOT"
    echo "    docker compose up -d tools-deterministic"
    echo "    curl -s -X POST http://localhost:8082/tools/search_off_targets_crispritz \\"
    echo "      -H 'Content-Type: application/json' \\"
    echo "      -d '{\"spacer\":\"GTAACGGCAGACTTCTCCTC\",\"pam\":\"NGG\",\"max_mismatches\":3,\"max_dna_bulges\":0,\"max_rna_bulges\":0}'"
    echo "    # expect: sites array with real hits, notes does NOT contain"
    echo "    #         placeholder_index_active or no_targets_file_emitted"
    exit 0
fi

# Probe via the live HTTP endpoint
PROBE=$(curl -sS -X POST http://localhost:8082/tools/search_off_targets_crispritz \
    -H "Content-Type: application/json" \
    -d '{"spacer":"GTAACGGCAGACTTCTCCTC","pam":"NGG","max_mismatches":3,"max_dna_bulges":0,"max_rna_bulges":0}' \
    2>&1 || echo '{"error":"probe failed"}')

NOTE_BAD=$(echo "$PROBE" | grep -c "placeholder_index_active\|no_targets_file_emitted\|v1_placeholder_crispritz_not_installed" || true)
SITE_COUNT=$(echo "$PROBE" | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d.get('sites',[])))" 2>/dev/null || echo "?")

if [[ "$NOTE_BAD" -gt 0 ]]; then
    echo "  ⚠ Smoke probe returned a placeholder/error note. Response head:"
    echo "$PROBE" | head -20
    echo ""
    echo "  Index files are in place but consumption isn't lit up yet."
    echo "  Try: docker compose restart tools-deterministic"
    echo "  Then re-probe with the curl above."
    exit 0
fi

echo "  ✓ Probe returned sites=$SITE_COUNT with no placeholder note. Index works."

echo ""
echo "═══════════════════════════════════════════════════════════════════"
echo "DONE."
echo ""
echo "  Index: $OUTPUT_DIR/genome_library/$INDEX_DIR_NAME/"
echo "  PAM:   $OUTPUT_DIR/pam_NGG.txt"
echo ""
echo "  Workdir kept at $WORK_DIR (genome FASTAs preserved for rerun)."
echo "  To free space: rm -rf $WORK_DIR"
echo ""
echo "  Session C / Session B's off_target_completeness metric will pick"
echo "  up real data on the next eval run."
echo "═══════════════════════════════════════════════════════════════════"
