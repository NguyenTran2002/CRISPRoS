"""Tiny gnomAD GraphQL client.

gnomAD's public GraphQL endpoint serves both AlphaMissense scores (under
`variant.in_silico_predictors` since v4) and gene-level constraint metrics
(under `gene.gnomad_constraint`). No auth; polite-pool concurrency cap.

The client exposes a single composite method `variant_with_constraint` that
returns a parsed dict with `alphamissense`, `constraint`, and `transcript_id`
keys. Internally it makes one GraphQL POST that fetches both the gene block
(with constraint) and the variant block (with the AlphaMissense predictor)
in one round trip. If the AlphaMissense predictor turns out to be
unaccessible via this query shape in production, the parser returns
`alphamissense=None` and the facade adds `"alphamissense"` to
`deferred_components` for that response. The gene constraint block is
independent.

gnomAD GraphQL schema reference: https://gnomad.broadinstitute.org/api
(public endpoint; introspection allowed). The query shape below was
constructed to be defensive about field availability — fields that may not
be populated on every gene return `None` cleanly through the parser.
"""

from __future__ import annotations

import asyncio
from typing import Any, Final

import httpx
import structlog

from shared.errors import RemoteDispatchError
from shared.http_client import get_http_client

_logger = structlog.get_logger(__name__)

_DEFAULT_BASE_URL: Final = "https://gnomad.broadinstitute.org/api"

# Single composite query. We pull the gene (with constraint metrics on its
# transcripts) and the gene's variants (filtered client-side by hgvsp + the
# requested transcript), and the variants' `in_silico_predictors` block which
# carries AlphaMissense in v4.
_QUERY: Final = """
query VariantWithConstraint($gene: String!) {
  gene(gene_symbol: $gene, reference_genome: GRCh38) {
    symbol
    canonical_transcript_id
    gnomad_constraint {
      pli
      oe_lof_upper
      mis_z
      syn_z
    }
    transcripts {
      transcript_id
    }
    variants(dataset: gnomad_r4) {
      hgvsp
      transcript_id
      in_silico_predictors {
        id
        value
        flags
      }
    }
  }
}
""".strip()


class GnomadClient:
    """Async gnomAD GraphQL client."""

    def __init__(
        self,
        *,
        base_url: str = _DEFAULT_BASE_URL,
        max_concurrent: int = 5,
    ) -> None:
        self._base_url = base_url
        self._semaphore = asyncio.Semaphore(max_concurrent)

    async def variant_with_constraint(
        self,
        *,
        gene_symbol: str,
        transcript_id: str | None,
        protein_consequence: str,
    ) -> dict[str, Any] | None:
        """Return parsed AlphaMissense + gene constraint for `protein_consequence`.

        Returns a dict shaped:
            {
                "alphamissense": {"value": float, "flags": list[str]} | None,
                "constraint": {"pli": ..., "loeuf": ..., "mis_z": ..., "syn_z": ...} | None,
                "transcript_id": str | None,  # the transcript the variant matched on
                "gene_symbol": str | None,
            }
        or `None` if gnomAD returned no gene block at all.
        """
        body = await self._post_graphql(_QUERY, {"gene": gene_symbol})
        gene = _get_dict(_get_dict(body, "data"), "gene")
        if not gene:
            _logger.info("gnomad_gene_missing", gene_symbol=gene_symbol)
            return None

        constraint = _extract_constraint(gene, transcript_id=transcript_id)
        variant_block = _find_variant(
            gene,
            protein_consequence=protein_consequence,
            transcript_id=transcript_id,
        )
        if variant_block is None:
            _logger.info(
                "gnomad_variant_missing",
                gene_symbol=gene_symbol,
                protein_consequence=protein_consequence,
            )
            am = None
            matched_transcript = transcript_id
        else:
            am = _extract_alphamissense(variant_block)
            matched_transcript = _coerce_optional_str(variant_block.get("transcript_id"))

        return {
            "alphamissense": am,
            "constraint": constraint,
            "transcript_id": matched_transcript,
            "gene_symbol": _coerce_optional_str(gene.get("symbol")),
        }

    async def _post_graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        client = get_http_client()
        async with self._semaphore:
            try:
                response = await client.post(
                    self._base_url,
                    json={"query": query, "variables": variables},
                    headers={"Accept": "application/json"},
                )
            except httpx.RequestError as exc:
                raise RemoteDispatchError(
                    tool_name="gnomad_client",
                    endpoint_url=self._base_url,
                    status_code=None,
                    body_excerpt=str(exc),
                ) from exc

        if response.status_code >= 400:
            raise RemoteDispatchError(
                tool_name="gnomad_client",
                endpoint_url=self._base_url,
                status_code=response.status_code,
                body_excerpt=response.text,
            )

        try:
            body: dict[str, Any] = response.json()
        except ValueError as exc:
            raise RemoteDispatchError(
                tool_name="gnomad_client",
                endpoint_url=self._base_url,
                status_code=response.status_code,
                body_excerpt=f"non-JSON response: {response.text[:200]}",
            ) from exc

        # gnomAD returns 200 + body.errors on GraphQL-level errors; surface those.
        errors = body.get("errors")
        if isinstance(errors, list) and errors:
            excerpt = str(errors)[:200]
            raise RemoteDispatchError(
                tool_name="gnomad_client",
                endpoint_url=self._base_url,
                status_code=response.status_code,
                body_excerpt=f"graphql_errors: {excerpt}",
            )
        return body


def _extract_constraint(
    gene: dict[str, Any], *, transcript_id: str | None
) -> dict[str, float | None] | None:
    """Return gene-level constraint; per-transcript constraint is not exposed.

    gnomAD's v4 schema dropped `gnomad_constraint` from the inline
    `Gene.transcripts` field (`GeneTranscript`). Per-transcript constraint
    is still queryable via a separate `transcript(transcript_id:)` root, but
    in practice the gene-level block (already keyed to the canonical
    transcript by gnomAD) covers every consumer path. We accept that mild
    fidelity loss rather than firing a second round trip per request.

    Returns `None` if no gene-level constraint block exists.
    """
    # `transcript_id` is accepted to keep the public signature stable even
    # though we no longer index by it.
    del transcript_id
    return _coerce_constraint(gene.get("gnomad_constraint"))


def _coerce_constraint(value: Any) -> dict[str, float | None] | None:
    if not isinstance(value, dict):
        return None
    # gnomAD v4 schema (2026): LOEUF is exposed as `oe_lof_upper` — the upper
    # bound of the 90% CI for the observed/expected loss-of-function ratio,
    # which is the literal definition of LOEUF. Older fixtures may still carry
    # the legacy `loeuf` key; accept either at parse time, expose as `loeuf`
    # at the parsed-output boundary so downstream consumers
    # (characterize_variant_effect, briefs, gold layer) keep the literature
    # name they expect.
    loeuf_raw = value.get("oe_lof_upper")
    if loeuf_raw is None:
        loeuf_raw = value.get("loeuf")
    out = {
        "pli": _coerce_optional_float(value.get("pli")),
        "loeuf": _coerce_optional_float(loeuf_raw),
        "mis_z": _coerce_optional_float(value.get("mis_z")),
        "syn_z": _coerce_optional_float(value.get("syn_z")),
    }
    if all(v is None for v in out.values()):
        return None
    return out


def _find_variant(
    gene: dict[str, Any],
    *,
    protein_consequence: str,
    transcript_id: str | None,
) -> dict[str, Any] | None:
    """Walk gene.variants for one matching hgvsp (and transcript_id if requested)."""
    for variant in _get_list(gene, "variants"):
        if not isinstance(variant, dict):
            continue
        if _coerce_optional_str(variant.get("hgvsp")) != protein_consequence:
            continue
        if transcript_id is not None:
            if _coerce_optional_str(variant.get("transcript_id")) != transcript_id:
                continue
        return variant
    return None


def _extract_alphamissense(variant: dict[str, Any]) -> dict[str, Any] | None:
    """Return {'value': float, 'flags': list[str]} for the AlphaMissense predictor, or None."""
    for pred in _get_list(variant, "in_silico_predictors"):
        if not isinstance(pred, dict):
            continue
        pred_id = _coerce_optional_str(pred.get("id"))
        if pred_id is None or pred_id.lower() != "alphamissense":
            continue
        value = _coerce_optional_float(pred.get("value"))
        if value is None:
            return None
        flags = pred.get("flags")
        flag_list: list[str] = []
        if isinstance(flags, list):
            for f in flags:
                if isinstance(f, str):
                    flag_list.append(f)
        return {"value": value, "flags": flag_list}
    return None


def _get_dict(obj: Any, key: str) -> dict[str, Any]:
    if not isinstance(obj, dict):
        return {}
    value = obj.get(key)
    if isinstance(value, dict):
        return value
    return {}


def _get_list(obj: Any, key: str) -> list[Any]:
    if not isinstance(obj, dict):
        return []
    value = obj.get(key)
    if isinstance(value, list):
        return value
    return []


def _coerce_optional_str(value: Any) -> str | None:
    if isinstance(value, str) and value:
        return value
    return None


def _coerce_optional_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):  # bool is an int subtype; guard explicitly
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


_singleton: GnomadClient | None = None


def get_gnomad_client() -> GnomadClient:
    global _singleton
    if _singleton is None:
        _singleton = GnomadClient()
    return _singleton


def reset_gnomad_client_cache() -> None:
    """Test helper: drop the cached singleton."""
    global _singleton
    _singleton = None
