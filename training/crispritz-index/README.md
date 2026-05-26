# CRISPRitz GRCh38 BWT index — RTX 5090 / WSL2 build

Builds the GRCh38 (NGG / SpCas9) BWT index that
`search_off_targets_crispritz` needs. Designed to run on the operator's
Windows RTX 5090 box inside WSL2 / Ubuntu 26.04 (native x86_64 — no
QEMU emulation penalty like on M1).

CRISPRitz indexing does NOT use the GPU. The 5090 is here purely for the
native x86 architecture.

## Operator: what to run on the Windows box

1. Open Ubuntu (WSL2) from Start menu.
2. Copy `build_on_rtx5090.sh` to your WSL2 home directory. From PowerShell:
   ```powershell
   wsl cp /mnt/c/Users/nguye/OneDrive/<wherever>/build_on_rtx5090.sh ~
   ```
   Or `wsl` in, then `cp /mnt/c/...` etc.
3. From the WSL2 shell:
   ```bash
   chmod +x ~/build_on_rtx5090.sh
   ~/build_on_rtx5090.sh
   ```
4. Walk away for 1-2 hours.
5. When done, the script prints next-steps. Transfer the resulting
   `.tar.gz` (~3-8 GB) to OneDrive; the M1 pulls it from there.

## Prereqs the script assumes

- Ubuntu 26.04 LTS in WSL2 (✓ confirmed from `wsl cat /etc/os-release`).
- ~15 GB free disk space in the WSL2 filesystem.
- Internet access (the script downloads ~3 GB of GRCh38 FASTA + ~200 MB of
  bioconda packages).
- Nothing else. `micromamba` installs itself if missing; everything else
  (wget, gunzip, bash, etc.) ships with Ubuntu by default.

**Do NOT run the script from a `/mnt/c/...` Windows-side path.** WSL2's
cross-filesystem performance is ~10x slower than native Linux FS;
indexing would take 10-20 hours instead of 1-2. Always work from
`~/crispritz-build/` (Linux filesystem).

## What gets produced

```
~/crispritz-build/
├── grch38/                                # per-chromosome FASTAs (~3 GB)
│   ├── chr1.fa
│   ├── chr2.fa
│   └── ... chrM.fa
├── pam_NGG.txt                            # 20Ns + NGG + length=3
├── genome_library/                        # the index itself (~3-8 GB)
│   └── NGG_2_GRCh38_NGG/                  # bwt + suffix array files
│       └── ... (binary index files)
└── transfer/
    └── grch38_ngg_crispritz_index.tar.gz  # for OneDrive transfer
```

## On the M1 after transfer

```bash
cd /Users/nnt/Documents/Developer/CRISPRoS
mkdir -p data/crispritz
tar -xzf ~/Downloads/grch38_ngg_crispritz_index.tar.gz -C data/crispritz/
```

Then update `docker-compose.yml` (or `.env`) so the
`tools-deterministic` service can mount it:

```yaml
services:
  tools-deterministic:
    volumes:
      - ./data/crispritz:/data/crispritz:ro
    environment:
      - CRISPRITZ_INDEX_PATH=/data/crispritz/genome_library
```

Then `docker compose restart tools-deterministic` and
`POST /tools/search_off_targets_crispritz` should return real sites
instead of `{"sites": [], "notes": ["placeholder_index_active"]}`.

## Reproducibility note

The GRCh38 FASTA is the soft-masked per-chromosome dump from UCSC
golden path (`https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/`).
Soft-masked = repeats lowercased but present. Sufficient for CRISPRitz's
mismatch-tolerant off-target search. This matches the pattern used by
`crisprDesign` and `crisprScore` in our `tools-ml` image.
