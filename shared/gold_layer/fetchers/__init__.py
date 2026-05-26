"""HTTP integrations to authoritative sources used by Stage 4 extraction.

Each fetcher returns a `SourceRecord` envelope (see
`shared.gold_layer.types`). All HTTP traffic flows through the shared
httpx.AsyncClient at `shared.http_client.get_http_client`.

Per-fetcher behavior:
- FDA openFDA (drug labels)            — required by A1, A2, A4
- ClinicalTrials.gov v2 REST           — required by A1, A2, A4, A8
- ClinVar via NCBI E-utilities         — required by A4, A5, A6
- HGNC REST                            — required by A6
- OMIM REST                            — required by A6 (throttled 1 req/s)
- UniProt REST                         — required by A11
- PubMed via NCBI E-utilities          — required by A3, A9
- Crossref REST                        — required by A3
- Mutalyzer REST                       — required by A5
- EMA EPAR (best-effort scrape)        — supplementary for A1/A2/A4
"""

from shared.gold_layer.fetchers.clinicaltrials import fetch_clinicaltrials
from shared.gold_layer.fetchers.clinvar import fetch_clinvar
from shared.gold_layer.fetchers.crossref import fetch_crossref
from shared.gold_layer.fetchers.ema import fetch_ema_epar
from shared.gold_layer.fetchers.fda import fetch_fda_label
from shared.gold_layer.fetchers.hgnc import fetch_hgnc
from shared.gold_layer.fetchers.mutalyzer import fetch_mutalyzer
from shared.gold_layer.fetchers.omim import fetch_omim
from shared.gold_layer.fetchers.pubmed import fetch_pubmed
from shared.gold_layer.fetchers.uniprot import fetch_uniprot

__all__ = [
    "fetch_clinicaltrials",
    "fetch_clinvar",
    "fetch_crossref",
    "fetch_ema_epar",
    "fetch_fda_label",
    "fetch_hgnc",
    "fetch_mutalyzer",
    "fetch_omim",
    "fetch_pubmed",
    "fetch_uniprot",
]
