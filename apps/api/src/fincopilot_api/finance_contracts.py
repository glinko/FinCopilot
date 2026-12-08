from datetime import date
from typing import Annotated, Literal, Self
from uuid import UUID

from fincopilot_financial_domain.entities import Account, Transaction
from fincopilot_financial_domain.models import ClassificationInput, EconomicType, Purpose, TaxReview
from fincopilot_financial_domain.money import Money
from pydantic import Field, field_validator, model_validator

from fincopilot_api.contracts import ApiModel, UtcDatetime


class MoneyValue(ApiModel):
    amount_minor: Annotated[
        str, Field(min_length=1, max_length=20, pattern=r"^(?:0|-?[1-9][0-9]*)$")
    ]
    currency: Literal["USD", "EUR"]
    currency_exponent: Literal[2]

    @field_validator("currency_exponent", mode="before")
    @classmethod
    def exact_exponent(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("Exponent requires an integer")
        return value

    @model_validator(mode="after")
    def bounded(self) -> Self:
        Money(int(self.amount_minor), self.currency, self.currency_exponent)
        return self

    def domain(self) -> Money:
        return Money(int(self.amount_minor), self.currency, self.currency_exponent)


def money_value(value: Money | None) -> MoneyValue | None:
    return None if value is None else MoneyValue.model_validate(value.to_json())


class AccountView(ApiModel):
    tenant_id: UUID
    id: UUID
    connection_id: UUID
    source_workspace_id: UUID
    name: str
    provider: Literal["mock", "quiltt", "manual"] = "mock"
    currency: str
    currency_exponent: int
    account_type: str
    ownership: str
    usage: str

    @classmethod
    def from_entity(cls, value: Account, tenant_id: UUID) -> "AccountView":
        return cls(
            tenant_id=tenant_id,
            id=value.id,
            connection_id=value.connection_id,
            source_workspace_id=value.source_workspace_id,
            name=value.details.name,
            provider=value.provider,
            currency=value.details.currency,
            currency_exponent=value.details.currency_exponent,
            account_type=value.details.account_type,
            ownership=value.details.ownership,
            usage=value.details.usage,
        )


class BalanceView(ApiModel):
    tenant_id: UUID
    id: UUID
    account_id: UUID
    balance_kind: Literal["cash", "debt", "other"]
    current: MoneyValue | None
    available: MoneyValue | None
    credit_limit: MoneyValue | None
    available_credit: MoneyValue | None
    observed_at: UtcDatetime | None
    recorded_at: UtcDatetime
    source_account_id: UUID | None = None
    binding_id: UUID | None = None
    source_current: bool = True
    retrieved_at: UtcDatetime | None = None
    timestamp_source: Literal["provider_record", "unknown"] = "unknown"
    timestamp_precision: Literal["instant", "unknown"] = "unknown"
    provider_source: str | None = None
    rule_version: str | None = None


class CashSummaryGroup(ApiModel):
    ownership: Literal["individual", "joint", "business", "unknown"]
    currency: Literal["USD", "EUR"]
    currency_exponent: Literal[2]
    known_current_minor: str | None
    account_count: int
    valued_account_count: int
    oldest_observed_at: UtcDatetime | None
    observation_complete: bool


class CashSummary(ApiModel):
    tenant_id: UUID
    mode: Literal["workspace", "unified"]
    workspace_ids: list[UUID]
    groups: list[CashSummaryGroup]


class TransactionView(ApiModel):
    tenant_id: UUID
    id: UUID
    account_id: UUID
    source_workspace_id: UUID
    source_revision: int
    allocation_revision: int
    classification_revision: int
    allocation_state: Literal["unresolved", "finalized", "needs_review"]
    amount: MoneyValue
    source_amount: MoneyValue
    source_sign: Literal["debit_negative", "debit_positive"]
    transaction_date: date
    status: Literal["pending", "posted", "removed"]
    merchant_name: str | None
    provider_category: str | None

    @classmethod
    def from_entity(cls, value: Transaction, tenant_id: UUID) -> "TransactionView":
        return cls(
            tenant_id=tenant_id,
            id=value.id,
            account_id=value.account_id,
            source_workspace_id=value.source_workspace_id,
            source_revision=value.source_revision,
            allocation_revision=value.allocation_revision,
            classification_revision=value.classification_revision,
            allocation_state=value.allocation_state,
            amount=MoneyValue.model_validate(value.facts.normalized().to_json()),
            source_amount=MoneyValue.model_validate(value.facts.source_amount.to_json()),
            source_sign=value.facts.source_sign,
            transaction_date=value.facts.transaction_date,
            status=value.facts.status,
            merchant_name=value.facts.merchant_name,
            provider_category=value.facts.provider_category,
        )


class ClassificationView(ApiModel):
    id: UUID
    revision: int
    source_revision: int
    purpose: Purpose
    category: str | None
    economic_type: EconomicType
    tax_review_status: TaxReview
    provenance: str
    confidence: str | None
    model_version: str | None
    review_status: str


class AllocationEntry(ApiModel):
    workspace_id: UUID
    amount: MoneyValue
    purpose: Literal["personal", "business", "unknown"] = "unknown"


class AllocationView(ApiModel):
    id: UUID
    revision: int
    source_revision: int
    entries: list[AllocationEntry]


class TransactionDetail(TransactionView):
    classification: ClassificationView | None
    active_allocations: AllocationView | None


class AllocationWrite(ApiModel):
    source_revision: int = Field(ge=1, le=2147483647, strict=True)
    allocation_revision: int = Field(ge=0, le=2147483647, strict=True)
    entries: list[AllocationEntry] = Field(min_length=1, max_length=100)


class ClassificationWrite(ApiModel):
    source_revision: int = Field(ge=1, le=2147483647, strict=True)
    classification_revision: int = Field(ge=0, le=2147483647, strict=True)
    purpose: Purpose = "unknown"
    category: str | None = Field(default=None, min_length=1, max_length=100)
    economic_type: EconomicType = "unknown"
    tax_review_status: TaxReview = "not_reviewed"

    def domain(self) -> ClassificationInput:
        return ClassificationInput(
            self.purpose, self.category, self.economic_type, self.tax_review_status
        )
