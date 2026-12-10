"""Selected-tenant synthetic human-review authority; never Owner impersonation."""

import re
from datetime import date as Date
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from pydantic import Field, StrictBool, field_validator, model_validator

from fincopilot_api.analytics_scope import scalar
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.finance_contracts import MoneyValue
from fincopilot_api.tenancy import VerifiedTenantTransaction

ACCOUNT_FIELDS = frozenset(
    {
        "label",
        "account_type",
        "currency",
        "currency_exponent",
        "current",
        "available",
        "observed_at",
    }
)
TRANSACTION_FIELDS = frozenset(
    {"date", "amount_minor", "currency", "currency_exponent", "status", "merchant"}
)
ALL_FIELDS = ACCOUNT_FIELDS | TRANSACTION_FIELDS
PURPOSE = "customer_financial_analysis"


def _date_only(value: object) -> object:
    if type(value) is Date or (
        isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)
    ):
        return value
    raise ValueError("Explicit date-only YYYY-MM-DD required")


class StaffDocument(ApiModel):
    document_id: str
    document_version: int
    document_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    tenant_id: UUID
    purpose: Literal["customer_financial_analysis"]
    content: str


class ScopedDecision(ApiModel):
    expected_revision: int = Field(ge=0, le=2147483646, strict=True)
    start: Date
    end_exclusive: Date
    request_id: UUID

    _dates = field_validator("start", "end_exclusive", mode="before")(_date_only)

    @model_validator(mode="after")
    def period(self) -> "ScopedDecision":
        if not 0 < (self.end_exclusive - self.start).days <= 3660:
            raise ValueError("Invalid staff period")
        return self


class AgreementDecision(ScopedDecision):
    workspace_ids: tuple[UUID, ...] = Field(min_length=1, max_length=100)
    action: Literal["accept", "refuse", "withdraw"]
    document_id: str = Field(min_length=1, max_length=64)
    document_version: int = Field(ge=1, strict=True)
    document_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    fields: tuple[str, ...] = Field(min_length=1, max_length=12)
    later_sources: StrictBool = False

    @model_validator(mode="after")
    def selected(self) -> "AgreementDecision":
        if (
            len(set(self.workspace_ids)) != len(self.workspace_ids)
            or not set(self.fields) <= ALL_FIELDS
            or len(set(self.fields)) != len(self.fields)
        ):
            raise ValueError("Invalid agreement scope")
        return self


class SourceRightsDecision(ScopedDecision):
    workspace_ids: tuple[UUID, ...] = Field(min_length=1, max_length=100)
    active: StrictBool

    @model_validator(mode="after")
    def unique_resources(self) -> "SourceRightsDecision":
        if len(set(self.workspace_ids)) != len(self.workspace_ids):
            raise ValueError("Duplicate source resources")
        return self


class DelegationDecision(ScopedDecision):
    recipient_id: UUID
    profile: Literal["statistics_analyst", "account_reviewer", "transaction_analyst"]
    customer_id: UUID
    account_ids: tuple[UUID, ...] = Field(min_length=1, max_length=100)
    fields: tuple[str, ...] = Field(min_length=1, max_length=12)
    active: StrictBool

    @model_validator(mode="after")
    def selected(self) -> "DelegationDecision":
        allowed = ACCOUNT_FIELDS if self.profile == "account_reviewer" else TRANSACTION_FIELDS
        if self.profile == "statistics_analyst":
            allowed = frozenset({"amount_minor", "currency", "currency_exponent"})
        if (
            not set(self.fields) <= allowed
            or len(set(self.account_ids)) != len(self.account_ids)
            or len(set(self.fields)) != len(self.fields)
        ):
            raise ValueError("Invalid delegation scope")
        return self


class AgreementState(ApiModel):
    customer_id: UUID
    revision: int
    state: Literal["accepted", "refused", "withdrawn", "quarantined"]
    workspace_ids: tuple[UUID, ...]
    account_ids: tuple[UUID, ...]
    fields: tuple[str, ...]
    start: Date
    end_exclusive: Date
    later_sources: bool
    document_id: str
    document_version: int
    document_digest: str
    recorded_at: UtcDatetime


class SourceRightsState(ApiModel):
    customer_id: UUID
    revision: int
    active: bool
    workspace_ids: tuple[UUID, ...]
    start: Date
    end_exclusive: Date
    purpose: Literal["customer_financial_analysis"]
    provider: Literal["mock"]
    environment: Literal["synthetic"]


class StaffAuthorityState(ApiModel):
    agreement: AgreementState | None
    source_rights: SourceRightsState | None


class DelegationState(ApiModel):
    recipient_id: UUID
    customer_id: UUID
    profile: Literal["statistics_analyst", "account_reviewer", "transaction_analyst"]
    revision: int
    active: bool
    account_ids: tuple[UUID, ...]
    fields: tuple[str, ...]
    start: Date
    end_exclusive: Date


class StaffReadQuery(ApiModel):
    kind: Literal["accounts", "transactions"]
    object_id: UUID | None = None
    customer_id: UUID | None = None
    account_id: UUID | None = None
    start: Date
    end_exclusive: Date
    fields: tuple[str, ...] = Field(min_length=1, max_length=12)
    search: str | None = Field(default=None, min_length=1, max_length=100)
    limit: int = Field(default=25, ge=1, le=25, strict=True)
    offset: int = Field(default=0, ge=0, le=10000, strict=True)

    _dates = field_validator("start", "end_exclusive", mode="before")(_date_only)

    @model_validator(mode="after")
    def bounded(self) -> "StaffReadQuery":
        allowed = ACCOUNT_FIELDS if self.kind == "accounts" else TRANSACTION_FIELDS
        if (
            not 0 < (self.end_exclusive - self.start).days <= 3660
            or not set(self.fields) <= allowed
            or len(set(self.fields)) != len(self.fields)
        ):
            raise ValueError("Invalid staff query")
        if "amount_minor" in self.fields and not {"currency", "currency_exponent"} <= set(
            self.fields
        ):
            raise ValueError("Exact money requires its explicit currency fields")
        return self


class StaffRecord(ApiModel):
    id: UUID
    customer_id: UUID
    workspace_id: UUID
    account_id: UUID | None = None
    label: str | None = None
    account_type: str | None = None
    currency: Literal["USD", "EUR"] | None = None
    currency_exponent: Literal[2] | None = None
    current: MoneyValue | None = None
    available: MoneyValue | None = None
    observed_at: UtcDatetime | None = None
    date: Date | None = None
    amount_minor: str | None = Field(default=None, pattern=r"^(?:0|-?[1-9][0-9]*)$", max_length=20)
    status: Literal["pending", "posted", "removed"] | None = None
    merchant: str | None = None


class StaffStatistic(ApiModel):
    currency: Literal["USD", "EUR"]
    currency_exponent: Literal[2]
    amount_minor: str = Field(pattern=r"^(?:0|-?[1-9][0-9]*)$", max_length=24)
    count: int


class StaffReadPage(ApiModel):
    items: tuple[StaffRecord, ...]
    statistics: tuple[StaffStatistic, ...]
    total_count: int
    next_offset: int | None
    revision: str
    coverage: Literal["authorized_selected_scope"]
    purpose: Literal["customer_financial_analysis"]


class StaffAuditItem(ApiModel):
    id: UUID
    actor_id: UUID
    customer_id: UUID | None
    action: str
    outcome: Literal["allowed", "denied"]
    revision: int | None
    recorded_at: UtcDatetime


class StaffAuditPage(ApiModel):
    items: tuple[StaffAuditItem, ...]
    next_offset: int | None


async def document(context: VerifiedTenantTransaction) -> StaffDocument:
    return StaffDocument.model_validate(await scalar(context, "SELECT app.staff_document()", {}))


async def current_authority(context: VerifiedTenantTransaction) -> StaffAuthorityState:
    return StaffAuthorityState.model_validate(await scalar(context, "SELECT app.staff_state()", {}))


async def agreement(context: VerifiedTenantTransaction, value: AgreementDecision) -> AgreementState:
    return AgreementState.model_validate(
        await scalar(
            context,
            "SELECT app.staff_agreement(CAST(:value AS jsonb))",
            {"value": value.model_dump_json()},
        )
    )


async def source_rights(
    context: VerifiedTenantTransaction, value: SourceRightsDecision
) -> SourceRightsState:
    return SourceRightsState.model_validate(
        await scalar(
            context,
            "SELECT app.staff_source_rights(CAST(:value AS jsonb))",
            {"value": value.model_dump_json()},
        )
    )


async def delegate(
    context: VerifiedTenantTransaction, value: DelegationDecision
) -> DelegationState:
    return DelegationState.model_validate(
        await scalar(
            context,
            "SELECT app.staff_delegate(CAST(:value AS jsonb))",
            {"value": value.model_dump_json()},
        )
    )


async def read(context: VerifiedTenantTransaction, value: StaffReadQuery) -> StaffReadPage:
    return StaffReadPage.model_validate(
        await scalar(
            context,
            "SELECT app.staff_read(CAST(:value AS jsonb))",
            {"value": value.model_dump_json()},
        )
    )


async def audit_page(
    context: VerifiedTenantTransaction, limit: int = 25, offset: int = 0
) -> StaffAuditPage:
    if (
        type(limit) is not int
        or not 1 <= limit <= 25
        or type(offset) is not int
        or not 0 <= offset <= 10000
    ):
        raise FinancialValidation("Invalid audit bounds")
    return StaffAuditPage.model_validate(
        await scalar(
            context, "SELECT app.staff_audit(:limit,:offset)", {"limit": limit, "offset": offset}
        )
    )


async def denied(
    context: VerifiedTenantTransaction,
    action: Literal[
        "agreement.accept",
        "agreement.refuse",
        "agreement.withdraw",
        "source_rights",
        "delegation",
        "read.accounts",
        "read.transactions",
    ],
) -> None:
    """Call only in a fresh verified transaction after an authority failure rolled back."""
    await scalar(context, "SELECT app.staff_denied(:action)", {"action": action})
