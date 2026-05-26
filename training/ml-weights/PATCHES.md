# Compatibility patches and architectural divergences

The CRISPRoS production CRISPR-M and DeepMEns wrappers ship as Path-B
"faithful PyTorch reimplementations of the published topology" with
deterministic untrained placeholder weights (see `services/tools-ml/crispr_m.py`
and `services/tools-ml/deepmens.py` for the full posture). This package
produces *real trained weights* for the CRISPRoS reimplementations on RTX 5090,
NOT for the upstream TensorFlow models. The two notable divergences from
upstream:

## 1. Framework choice — PyTorch, not TensorFlow

**Upstream CRISPR-M:** TensorFlow 2.9 / Keras 2.9 / Python 3.8.
**Upstream DeepMEns:** TensorFlow 2.4 / Python 3.7 (Python 3.7 EOL 2023).

Modernizing the upstream TF model code under TF ≥2.16 (the minimum required
for native Blackwell sm_120 support) was scoped out per the package spec:
the simpler and lower-risk path was to skip TF entirely and train the
existing PyTorch reimplementation (already vendored in CRISPRoS) directly.
This eliminates:

- The Blackwell + old-TF compatibility risk (no upstream model code to port).
- The TF→PyTorch state_dict transcription step (would have to rebuild the
  conversion logic for every weight tensor).
- Python 3.7 dependency hell (DeepMEns upstream pin).

The training scripts use **PyTorch nightly cu128** wheels, which include
Blackwell (sm_120) kernels. Stable PyTorch <2.6 does NOT.

## 2. CRISPR-M topology — simplified single-branch

**Upstream:** three-branch network (multi-view CNN+BiLSTM with three encoding
schemes — base-pair vocabulary, 6-dimensional pair codes, base vocabulary —
plus a Transformer self-attention block); ~1.7M parameters.

**CRISPRoS reimpl:** single-branch Conv1d-Conv1d-BiLSTM-Linear with the
simpler 8-channel one-hot encoding (4 spacer + 4 OT). Much smaller
parameter count.

The trade-off is documented in `services/tools-ml/crispr_m.py`. This package
trains the CRISPRoS topology; the produced weights match its shape exactly.
The trained scorer is therefore a faithful reproduction of the CRISPRoS
topology trained on CIRCLE — not a reproduction of the upstream paper's
reported numbers.

## 3. DeepMEns topology — context channels added

**Upstream:** five sub-regressors (CNN + Transformer × 2 + LSTM + Attention)
ensemble taking just a 21-mer sgRNA + DNA shape features + RNA secondary
structure + hand-crafted biological features.

**CRISPRoS reimpl:** single Conv1d-Conv1d-BiLSTM-Linear branch with input
shape (4, 50) — 20-nt spacer one-hot in cols 0..19 + 30-nt target context
in cols 20..49.

The published DeepMEns datasets (WT/HF1/esp CSVs) do NOT include a target
context window — only the 21-mer sgRNA. When we feed the upstream WT data
into the CRISPRoS architecture, the spacer occupies cols 0..19 (trimming
the 21st base — typically position 21 in the published encoding) and the
context cols 20..49 are zeroed.

**Operational implication:** the produced weights learn to ignore the
context columns (gradients through those channels are always zero during
training). At inference time in CRISPRoS, callers passing
`target_context=None` (or a target_context shorter than 30 nt) will get
exactly the same model behavior the weights were trained against. Callers
who DO pass a 30-nt context window will get a numerical output that the
model has never seen at training time — the context channels are unweighted
because they were always zero during fit. This is biologically equivalent
to "DeepMEns sgRNA-only mode" — context-aware behavior would require a
future revision of the upstream data to add genomic context per sgRNA.

The CRISPRoS `_DeepMEnsArchitecture` docstring already calls out the
"sequence-only branch" nature of the v1 build. No CRISPRoS code change is
needed to consume these weights — only the IS_PLACEHOLDER=False flip.

## 4. Per-21mer trimming for DeepMEns

`scripts/train_deepmens.py` trims the upstream 21-mer to a 20-mer by
dropping the last base (`spacer = row['21mer'][:20]`). The dropped position
in the upstream encoding is the PAM-proximal "+1" position which the
published DeepMEns paper sometimes calls "position 21". A future revision
could parametrize this (drop first vs last base, take middle 20, etc.); the
current pick maximizes alignment with the canonical 20-nt SpCas9 spacer
convention used elsewhere in CRISPRoS.

## 5. DNA shape + bio-feature channels — dropped

The upstream DeepMEns ensemble takes additional inputs:
- DNA shape features (EP, HelT, MGW, ProT, Roll) — extracted via
  third-party tools from the target genomic context.
- Hand-crafted biological features (~50-dimensional vector per sgRNA).
- RNA secondary structure (dot-bracket encoding via ViennaRNA).

None of these are inputs to the CRISPRoS reimplementation. The single-branch
4-channel one-hot is the entire input. This is consistent with the
CRISPRoS-side Path-B design (see `services/tools-ml/deepmens.py` docstring).

## 6. Training data subset

CIRCLE (CRISPR-M) and WT (DeepMEns) are the only datasets bundled. The
upstream papers also use HF1/esp/SITE/GUIDE_*/PKD/PDH datasets for various
ablations. Adding those is straightforward — drop the CSV into
`data/<tool>/`, extend the loader to take a `--dataset` flag — but is
deferred per the package spec's "smallest viable training surface" posture.

---

If a future revision wants the published paper's exact behavior (rather
than just a CRISPRoS-shape weights file), the operator must (a) modernize
the upstream TF code under TF ≥2.16 on the RTX 5090, (b) train each
ensemble member, (c) write a TF→PyTorch transcription converter for the
three-branch CRISPR-M architecture (or the five-regressor DeepMEns
ensemble), and (d) update `services/tools-ml/crispr_m.py` +
`services/tools-ml/deepmens.py` to match the upstream shape. None of that
is needed for v1.
