"""A1 — Gene-therapy product-class confusion.

Atomic fields the grader checks: brand name, generic name, mechanism class
(nuclease / base-editing / prime-editing / lentiviral / AAV-other), target
gene, editing enzyme (if any), vector, ex-vivo vs in-vivo route,
indication, approval status, approval agency (FDA / EMA / PMDA), approval
date (ISO).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

MechanismClass = Literal[
    "nuclease",
    "base-editing",
    "prime-editing",
    "lentiviral-gene-addition",
    "aav-gene-addition",
    "rnai-asio",
    "other",
    "unknown",
]
DeliveryRoute = Literal["ex-vivo", "in-vivo", "unknown"]
ApprovalStatus = Literal[
    "approved",
    "investigational",
    "phase-1",
    "phase-2",
    "phase-3",
    "discontinued",
    "preclinical",
    "unknown",
]


class A1Fields(BaseModel):
    therapy_brand_name: str = Field(description="Trade name, e.g. 'Casgevy'")
    therapy_generic_name: str | None = Field(
        default=None,
        description="Generic name, e.g. 'exa-cel'",
    )
    mechanism_class: MechanismClass
    target_gene: str | None = Field(
        default=None,
        description="HGNC symbol of edited gene, e.g. 'BCL11A'",
    )
    editing_enzyme: str | None = Field(
        default=None,
        description="e.g. 'SpCas9', 'Cas12a', 'ABE8e', 'PE2'; null if non-editing",
    )
    vector: str | None = Field(
        default=None,
        description="e.g. 'LNP', 'AAV6', 'BB305 lentivirus', 'electroporation'",
    )
    delivery_route: DeliveryRoute
    indication: str | None = Field(
        default=None,
        description="Disease/condition, e.g. 'sickle cell disease', 'TTR amyloidosis'",
    )
    approval_status: ApprovalStatus
    approval_agency: str | None = Field(
        default=None,
        description="Agency code if approved, e.g. 'FDA', 'EMA', 'MHRA'",
    )
    approval_date: str | None = Field(
        default=None,
        description="ISO date of first marketing authorization, e.g. '2023-12-08'",
    )
    application_number: str | None = Field(
        default=None,
        description="FDA BLA/NDA number or EMA EPAR ID where applicable",
    )
