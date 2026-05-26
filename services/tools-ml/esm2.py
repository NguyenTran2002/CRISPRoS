"""Local CPU ESM-2 inference for variant log-likelihood-ratio scoring.

Loads facebook/esm2_t33_650M_UR50D lazily on first call. CPU-only — see
CLAUDE.md cross-platform reproducibility section. The model and tokenizer
together occupy ~2.5 GB resident memory; loading takes ~30s on first call,
inference takes ~10-30s on M1 Max CPU.

The torch / transformers imports happen inside `get_esm2_model()` so
`import esm2` itself remains cheap (no model libs pulled at app startup).
"""

from __future__ import annotations

import threading
from typing import Any, Final

import structlog

_logger = structlog.get_logger(__name__)

MODEL_ID: Final = "facebook/esm2_t33_650M_UR50D"

# Three-letter to one-letter amino-acid map (standard 20 + selenocysteine / pyrrolysine).
_AA_THREE_TO_ONE: Final[dict[str, str]] = {
    "Ala": "A", "Arg": "R", "Asn": "N", "Asp": "D", "Cys": "C",
    "Glu": "E", "Gln": "Q", "Gly": "G", "His": "H", "Ile": "I",
    "Leu": "L", "Lys": "K", "Met": "M", "Phe": "F", "Pro": "P",
    "Ser": "S", "Thr": "T", "Trp": "W", "Tyr": "Y", "Val": "V",
    "Sec": "U", "Pyl": "O",
}  # fmt: skip

_VALID_ONE_LETTER: Final = frozenset(_AA_THREE_TO_ONE.values())

_model: Any = None
_tokenizer: Any = None
# Lock for the lazy init. Without this, concurrent first-callers race —
# they all see _model is None, all call from_pretrained, and one of the
# .to() calls hits a half-initialized meta-device model producing
# `NotImplementedError: Cannot copy out of meta tensor` (observed during
# Stage 7C eval N=3 parallel runs on case A's HBB E6V characterization).
# Threading lock (not asyncio.Lock) because callers reach this through
# asyncio.to_thread → it runs on the threadpool, not the event loop.
_load_lock = threading.Lock()


def get_esm2_model() -> tuple[Any, Any]:
    """Lazy-load the ESM-2 model and tokenizer. CPU device."""
    global _model, _tokenizer
    if _model is not None and _tokenizer is not None:
        return _model, _tokenizer
    with _load_lock:
        # Double-checked locking: another caller may have populated the
        # globals while we were waiting for the lock.
        if _model is not None and _tokenizer is not None:
            return _model, _tokenizer
        import torch
        from transformers import AutoModelForMaskedLM, AutoTokenizer

        _logger.info("esm2_loading", model_id=MODEL_ID)
        tok = AutoTokenizer.from_pretrained(MODEL_ID)
        mdl = AutoModelForMaskedLM.from_pretrained(MODEL_ID)
        mdl.eval()
        # Force CPU device explicitly; never accidentally pick up MPS/CUDA in prod.
        mdl.to(torch.device("cpu"))
        # Publish only after fully loaded — concurrent peekers in the
        # fast path (no lock) see either both None or both populated,
        # never a half-initialized model in meta-device state.
        _tokenizer = tok
        _model = mdl
        _logger.info("esm2_loaded", model_id=MODEL_ID)
    return _model, _tokenizer


def reset_esm2_cache() -> None:
    """Test helper: drop the cached model and tokenizer."""
    global _model, _tokenizer
    with _load_lock:
        _model = None
        _tokenizer = None


def compute_variant_llr(
    *,
    protein_sequence: str,
    position: int,
    wildtype_aa: str,
    variant_aa: str,
) -> float:
    """Return log(P(variant_aa) / P(wildtype_aa)) at the masked substitution site.

    Algorithm:
    1. Tokenize the sequence; mask the residue at `position` (1-based → token index).
    2. Forward the masked sequence through the model; get logits at the mask position.
    3. Softmax over the amino-acid vocabulary tokens.
    4. Return ln(P[variant]) - ln(P[wildtype]).

    The position is 1-based. ESM-2's tokenizer prepends a CLS token at index 0,
    so position `i` in the sequence corresponds to token index `i`.
    """
    import torch

    model, tokenizer = get_esm2_model()
    inputs = tokenizer(protein_sequence, return_tensors="pt", add_special_tokens=True)
    # Tokenizer prepends a CLS token, so position i in the sequence is at token index i.
    mask_token_id = tokenizer.mask_token_id
    inputs["input_ids"][0, position] = mask_token_id

    with torch.no_grad():
        logits = model(**inputs).logits  # [1, L, vocab]

    log_probs = torch.log_softmax(logits[0, position], dim=-1)
    wt_id = tokenizer.convert_tokens_to_ids(wildtype_aa)
    var_id = tokenizer.convert_tokens_to_ids(variant_aa)
    return float(log_probs[var_id] - log_probs[wt_id])


def parse_hgvs_p(hgvs_p: str) -> tuple[str, int, str]:
    """Parse an HGVS-p string into (wt_aa_1letter, position_1_based, var_aa_1letter).

    Accepts both three-letter form (`p.Glu7Val`, `p.Arg175His`) and one-letter
    form (`p.E6V`, `p.G12D`). Optional leading `p.` is required; the rest must
    be <WT><pos><VAR>.

    NOTE: legacy HBB nomenclature uses "E6V" while modern HGVS reports
    "Glu7Val" for the same residue (position shift because of the initiator
    methionine). This parser returns the position as written — callers are
    responsible for canonicalizing across naming conventions.

    Raises ValueError on any unparseable input or unknown amino-acid code.
    """
    if not hgvs_p.startswith("p."):
        raise ValueError(f"HGVS-p must start with 'p.': {hgvs_p!r}")
    body = hgvs_p[2:]
    if len(body) < 3:
        raise ValueError(f"HGVS-p body too short: {hgvs_p!r}")

    # Try three-letter form first (alphabetic prefix of length 3).
    if body[:3].isalpha() and body[0].isupper() and body[1:3].islower():
        wt_three = body[:3]
        wt = _AA_THREE_TO_ONE.get(wt_three)
        if wt is None:
            raise ValueError(f"Unknown three-letter wildtype amino acid: {wt_three!r}")
        rest = body[3:]
        # Strip trailing three-letter variant code.
        if len(rest) < 4:
            raise ValueError(f"HGVS-p three-letter form malformed: {hgvs_p!r}")
        var_three = rest[-3:]
        if not (var_three[0].isupper() and var_three[1:].islower()):
            raise ValueError(f"HGVS-p three-letter form malformed: {hgvs_p!r}")
        var = _AA_THREE_TO_ONE.get(var_three)
        if var is None:
            raise ValueError(f"Unknown three-letter variant amino acid: {var_three!r}")
        pos_str = rest[:-3]
        if not pos_str.isdigit():
            raise ValueError(f"HGVS-p position not an integer: {hgvs_p!r}")
        return wt, int(pos_str), var

    # One-letter form: <upper><digits><upper>.
    if not (body[0].isupper() and body[-1].isupper()):
        raise ValueError(f"HGVS-p one-letter form malformed: {hgvs_p!r}")
    wt = body[0]
    var = body[-1]
    pos_str = body[1:-1]
    if not pos_str.isdigit():
        raise ValueError(f"HGVS-p position not an integer: {hgvs_p!r}")
    if wt not in _VALID_ONE_LETTER:
        raise ValueError(f"Unknown one-letter wildtype amino acid: {wt!r}")
    if var not in _VALID_ONE_LETTER:
        raise ValueError(f"Unknown one-letter variant amino acid: {var!r}")
    return wt, int(pos_str), var
