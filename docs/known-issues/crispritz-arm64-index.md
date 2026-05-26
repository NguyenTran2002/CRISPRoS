# STAGE 7B SESSION B — BLOCKER: CRISPRitz subprocess incompatibility

> **RESOLVED 2026-05-25 evening (commits 40a1bc2 + 2882ac4).** Arm64
> rebuild via `training/crispritz-index/build_on_arm64_macos.sh` lands
> a working index at `data/crispritz/genome_library/NGG_GRCh38_NGG/`
> (109s wall search, finds HBB chr11:5226981 0-mm exact match + chr6
> off-targets via live HTTP probe). Operator authorized a tools-
> deterministic carve-out for three compounded bug fixes that surfaced
> during verification (see commit 2882ac4 body): (1) wrapper missing
> `-r` output-type flag in argv, (2) parser hard-coded to 11-column
> format but crispritz 2.6.6 emits 10, (3) build script's manifest
> file was inside the index dir (rejected by CRISPRitz). 549 non-slow
> tests passing (+2 regressions for these fixes).
>
> File preserved per the audit-trail convention (see CLAUDE.md
> "Session resume prompts" section). Original diagnosis below.

**Status:** carried-forward to v2; non-blocking for Session B closeout.
**Date:** 2026-05-25 mid-afternoon (Session B, Phase B.2).

## What was attempted

Per Phase B.2 of `session-prompts/STAGE7B_SESSION_B_RESUME.txt`:

1. Verified CRISPRitz GRCh38 index untarred at
   `data/crispritz/genome_library/NGG_GRCh38_NGG/` (71 .bin files, 6.7 GB,
   gitignored).
2. Added mount + env to `tools-deterministic` in `docker-compose.yml`:
   ```yaml
   volumes:
     - ./data/crispritz/genome_library/NGG_GRCh38_NGG:/data/crispritz/genome_library/NGG_0_GRCh38_NGG:ro
   environment:
     CRISPRITZ_GENOME_INDEX: /data/crispritz/genome_library/NGG_0_GRCh38_NGG
   ```
3. The bind-mount uses a **renamed target path** because the upstream
   CRISPRitz `searchTST` Python wrapper at
   `/opt/micromamba/envs/tools/bin/crispritz.py:147` parses `max_bulges`
   from the index dir name via
   `dirTSTgenome.split("/")[-2].split("_")[1]`. The operator's index dir
   `NGG_GRCh38_NGG` has `"GRCh38"` in position [1], which fails the
   subsequent `int(max_bulges)` check at line 202. Renaming the target
   to `NGG_0_GRCh38_NGG` makes position [1]="0", which the parser
   accepts.

## What broke

After the rename workaround cleared the Python-wrapper parse error,
the underlying C++ `searchTST` binary fails before producing any
output:

```
USED THREADS 1
Error on reading the PAM, input char is not an IUPAC nucleotide: �
Error on reading the PAM, input char is not an IUPAC nucleotide: �
terminate called after throwing an instance of 'std::length_error'
  what():  vector::_M_default_append
Search START
Search END
Search runtime: 0.003 seconds
```

The Python wrapper then exits 0 (it doesn't check the C++ binary's
status), and the .targets.txt output is created but empty. The
`crispritz_client.py` parser sees the empty file and returns
`{"sites": [], "notes": ["no_targets_file_emitted"]}` — which the
agent absorbs gracefully but provides no real off-target enumeration.

Calling the searchTST binary directly (`searchTST <dir> <guide> <mm>
<bDNA> <bRNA> <PAM> <name> t 1 0`) produces a different error:

```
terminate called after throwing an instance of 'std::out_of_range'
  what():  basic_string::substr: __pos (which is 18446744073709551615)
           > this->size() (which is 0)
```

— a `std::string::npos` propagating into `.substr()`, indicative of an
unexpected empty/missing field somewhere in the index metadata.

## Root cause hypothesis

The operator's CRISPRitz index was built on a **Linux x86_64**
WSL2 host (per `training/crispritz-index/build_on_rtx5090.sh`) using
`crispritz 2.7.0` from bioconda. The container runs on **aarch64**
(M1 Max Apple Silicon → native arm64 docker). The .bin index files
appear to contain a mix of architecture-sensitive content (pointer-size
encoding, struct alignment) that the aarch64 `searchTST` binary cannot
decode.

Note: the Python wrapper at `crispritz.py 2>&1 | head -1` reports
`version 2.6.6` even though micromamba reports `crispritz 2.7.0`.
This version-string discrepancy is upstream and not the cause; the
real version is 2.7.0 on both build + consume sides per the build
script's bioconda channel pin.

## Why this is not a hard blocker for Session B shipping

- The CRISPRitz placeholder branch in `crispritz_client.py:87-89` has
  always been the working production behavior (Stage 2 through Stage
  7). Production agent absorbs the tool failures gracefully via the
  `tool_dispatch_failed` ReAct path — no Phase-5 sub-loop crashes.
- Session A's actual wins (`target_region` schema + `design_sgrnas.R`
  fix) are independent of the CRISPRitz wiring; they enabled HBB HDR
  to enumerate 66 sgRNAs end-to-end.
- The `off_target_completeness` Tier 1 metric (Phase B.3) is
  implemented with N/A semantics when CRISPRitz returns errors or
  empty — same as the placeholder-active branch. The metric still
  reports correctly; the pass-rate is just N/A for guides whose
  re-enumeration call fails.

## v2 carry-forward

Three options for v2:

**Option A — rebuild on arm64.** Run `build_on_rtx5090.sh` (modified
to skip the WSL2-specific Windows-transfer steps) on the M1 Max
directly inside the `tools-deterministic` container or a sibling
arm64 build env. Wall ~2-4 hours on M1 Max. Then the existing
docker-compose mount lights up automatically.

**Option B — cross-arch index.** Use a multi-arch crispritz build,
or pin crispritz to a version with a documented arch-independent
serialization format. Risky — upstream may not support this.

**Option C — replace CRISPRitz.** The architecture's
`SearchOffTargetsCrispritzOutput` schema is the contract; the
implementation could be swapped to a different off-target enumerator
(e.g., Cas-OFFinder, FlashFry, CRISPRoffT). Operator-time call. Cost
~6-12 hrs to swap + re-test.

The current `docker-compose.yml` mount + env config stays in place so
that **option A is a one-step fix** when the operator authorizes it.
No further code changes required.

## What the closeout reports

Production metrics in the Session B eval re-run reflect the Session
A schema/R-script fixes only — CRISPRitz off-target enumeration was
NOT exercised in this run. The 10% → X% Tier 2 lift (if any) is
purely from Session A's wins. The `off_target_completeness` metric
contributes 0 evidence in either direction (all guides → N/A on the
re-enumeration call).

— Session B, 2026-05-25 mid-afternoon
