"""Per-category Pydantic schemas for gold-layer fields.

Each schema is a JSON-schema generator the extraction loop feeds into
OpenAI's `response_format` for structured output. The schemas encode the
*atomic* fields the Tier-2 grader will check per `architecture-v2.md §5.5`.

A7 (ACMG PS3/BS3) is deferred per the 2026-05-23 user decision
(see CLAUDE.md "Stage 4 — gold layer construction").
"""

from shared.gold_layer.schemas.a1 import A1Fields
from shared.gold_layer.schemas.a2 import A2Fields
from shared.gold_layer.schemas.a3 import A3Fields
from shared.gold_layer.schemas.a4 import A4Fields
from shared.gold_layer.schemas.a5 import A5Fields
from shared.gold_layer.schemas.a6 import A6Fields
from shared.gold_layer.schemas.a8 import A8Fields
from shared.gold_layer.schemas.a9 import A9Fields
from shared.gold_layer.schemas.a10 import A10Fields
from shared.gold_layer.schemas.a11 import A11Fields

# Category-id -> Pydantic class. The extraction loop dispatches by this map.
CATEGORY_SCHEMAS = {
    "A1": A1Fields,
    "A2": A2Fields,
    "A3": A3Fields,
    "A4": A4Fields,
    "A5": A5Fields,
    "A6": A6Fields,
    "A8": A8Fields,
    "A9": A9Fields,
    "A10": A10Fields,
    "A11": A11Fields,
}

__all__ = [
    "A1Fields",
    "A2Fields",
    "A3Fields",
    "A4Fields",
    "A5Fields",
    "A6Fields",
    "A8Fields",
    "A9Fields",
    "A10Fields",
    "A11Fields",
    "CATEGORY_SCHEMAS",
]
