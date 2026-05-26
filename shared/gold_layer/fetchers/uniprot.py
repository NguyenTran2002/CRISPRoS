"""UniProt REST fetcher.

Endpoint: https://rest.uniprot.org/uniprotkb/<accession>.json
"""

from __future__ import annotations

from shared.gold_layer.fetchers._common import get_json
from shared.gold_layer.types import SourceRecord, utc_now_iso

UNIPROT_BASE = "https://rest.uniprot.org/uniprotkb"


async def fetch_uniprot(accession: str) -> SourceRecord:
    accession = accession.strip().upper()
    url = f"{UNIPROT_BASE}/{accession}.json"
    data = await get_json(url)
    name = (data.get("proteinDescription") or {}).get("recommendedName") or {}
    full_name = (name.get("fullName") or {}).get("value", "")
    gene = ""
    genes = data.get("genes") or []
    if genes and genes[0].get("geneName"):
        gene = (genes[0].get("geneName") or {}).get("value", "")
    return SourceRecord(
        source_name="uniprot",
        source_url=f"https://www.uniprot.org/uniprotkb/{accession}/entry",
        snapshot_date=str(data.get("entryAudit", {}).get("lastAnnotationUpdateDate", ""))
        or utc_now_iso()[:10],
        raw_payload=data,
        quote_index={
            "accession": accession,
            "protein_name": full_name,
            "primary_gene": gene,
        },
    )
