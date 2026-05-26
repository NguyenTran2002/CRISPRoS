#!/usr/bin/env bash
#
# Build a GRCh38 CRISPRitz BWT index on a Linux x86_64 machine (designed
# for operator's Windows RTX 5090 box running WSL2 / Ubuntu 26.04).
#
# CRISPRitz indexing is CPU-bound, single-threaded for the core BWT pass,
# and does NOT use the GPU. The reason this script lives on the RTX 5090
# box is that the box is native x86_64 — vs the dev M1 Max which would
# need QEMU emulation at ~10x slowdown.
#
# Wall time on a modern x86 box: 1-2 hours.
# Output size: ~3-8 GB depending on tolerance settings.
#
# Run inside WSL2 from a path on the Linux filesystem (e.g. ~/crispritz-build).
# DO NOT run from /mnt/c/... — WSL2 cross-FS performance is ~10x slower.

set -euo pipefail

# ───────────────────────────────────────────────────────────────────────
# Config
# ───────────────────────────────────────────────────────────────────────

BUILD_DIR="${BUILD_DIR:-$HOME/crispritz-build}"
GENOME_DIR="$BUILD_DIR/grch38"
PAM_FILE="$BUILD_DIR/pam_NGG.txt"
INDEX_NAME="GRCh38_NGG"

# Pinned bioconda channel — matches the pattern in
# services/tools-deterministic/Dockerfile so the same crispritz version
# is used in CRISPRoS Docker and on the RTX 5090 indexer.
MAMBA_ENV_NAME="crispritz_indexer"

# GRCh38 source: UCSC's per-chromosome dump (already split — what
# crispritz expects). Soft-masked FASTA is fine for indexing.
UCSC_BASE="https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes"

# ───────────────────────────────────────────────────────────────────────
# Setup
# ───────────────────────────────────────────────────────────────────────

mkdir -p "$BUILD_DIR" "$GENOME_DIR"
cd "$BUILD_DIR"

echo "[1/6] Installing micromamba (if not present)..."
if ! command -v micromamba >/dev/null 2>&1; then
    "${SHELL}" <(curl -L micro.mamba.pm/install.sh)
    # The installer writes shell init; re-source so micromamba is on PATH.
    eval "$(~/.local/bin/micromamba shell hook --shell bash)"
fi

# Ensure shell hook is active even if micromamba was pre-installed.
eval "$(micromamba shell hook --shell bash)"

echo "[2/6] Creating bioconda env with crispritz..."
micromamba create -y -n "$MAMBA_ENV_NAME" -c bioconda -c conda-forge \
    crispritz \
    wget
micromamba activate "$MAMBA_ENV_NAME"

echo "[3/6] Downloading GRCh38 per-chromosome FASTA from UCSC..."
# Standard human chromosomes only. crispritz handles per-chromosome
# files in a directory; this is the format it expects.
for chr in $(seq 1 22) X Y M; do
    out="$GENOME_DIR/chr${chr}.fa.gz"
    if [[ -f "${out%.gz}" ]]; then
        echo "  chr${chr}: already downloaded + unzipped, skipping"
        continue
    fi
    if [[ ! -f "$out" ]]; then
        echo "  chr${chr}: downloading..."
        wget -q -O "$out" "${UCSC_BASE}/chr${chr}.fa.gz"
    fi
    echo "  chr${chr}: unzipping..."
    gunzip -f "$out"
done

echo "[4/6] Writing PAM file (SpCas9 NGG, 20-nt spacer)..."
# Format: 20Ns + NGG, length of PAM = 3
# crispritz convention: <spacer_with_PAM> <pam_length>
printf "NNNNNNNNNNNNNNNNNNNNNGG 3\n" > "$PAM_FILE"

echo "[5/6] Running crispritz index-genome (1-2 hours, single-threaded)..."
# Index name is what callers use to reference this index in
# crispritz.py search calls. The output is a directory named
# "genome_library/" with subdirs per (name, PAM) combination.
crispritz.py index-genome "$INDEX_NAME" "$GENOME_DIR" "$PAM_FILE"

echo "[6/6] Packing index for transfer..."
TRANSFER_DIR="$BUILD_DIR/transfer"
mkdir -p "$TRANSFER_DIR"
# The index lives in ./genome_library/ — bundle it + the PAM file
# (which the consumer needs to invoke searches against this index).
tar -czf "$TRANSFER_DIR/grch38_ngg_crispritz_index.tar.gz" \
    genome_library \
    pam_NGG.txt
SIZE=$(du -h "$TRANSFER_DIR/grch38_ngg_crispritz_index.tar.gz" | cut -f1)

echo ""
echo "═══════════════════════════════════════════════════════════════════"
echo "DONE."
echo ""
echo "Output archive: $TRANSFER_DIR/grch38_ngg_crispritz_index.tar.gz ($SIZE)"
echo ""
echo "Next steps (operator):"
echo "  1. Copy the archive to OneDrive (drag-drop in Windows File Explorer"
echo "     from \\\\wsl\$\\Ubuntu$TRANSFER_DIR\\ ... )"
echo "  2. Pull on the M1 from OneDrive."
echo "  3. Unpack into the CRISPRoS repo:"
echo "       cd /Users/nnt/Documents/Developer/CRISPRoS"
echo "       mkdir -p data/crispritz"
echo "       tar -xzf <archive> -C data/crispritz/"
echo "  4. Set the env var in docker-compose.yml (or .env):"
echo "       CRISPRITZ_INDEX_PATH=/data/crispritz/genome_library"
echo "  5. docker compose restart tools-deterministic"
echo "═══════════════════════════════════════════════════════════════════"
