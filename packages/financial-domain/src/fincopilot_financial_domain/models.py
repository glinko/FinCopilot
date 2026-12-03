import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.money import Money

AccountType = Literal["checking","savings","credit_card","loan","other"]
Ownership = Literal["individual","joint","business","unknown"]
Usage = Literal["personal","business","mixed","unknown"]
Purpose = Literal["personal","business","mixed","transfer","unknown"]
EconomicType = Literal["income","expense","transfer","refund","financing","credit_card_repayment","owner_related","unknown"]
Provenance = Literal["bank_provider","fingoal","internal_rule","ml_model","llm_suggestion","user_confirmed","accountant_reviewed"]
TaxReview = Literal["not_reviewed","candidate","excluded","professional_review_needed"]


def text_value(value: str | None, maximum: int, optional: bool = False) -> None:
    if value is None and optional:
        return
    if not isinstance(value,str) or not 1<=len(value)<=maximum or not value.strip() or any(unicodedata.category(c).startswith("C") for c in value):
        raise FinancialValidation("Text field is invalid")


@dataclass(frozen=True, slots=True)
class AccountInput:
    external_id: str
    name: str
    currency: str
    currency_exponent: int
    account_type: AccountType = "other"
    ownership: Ownership = "unknown"
    usage: Usage = "unknown"

    def __post_init__(self) -> None:
        text_value(self.external_id,128)
        text_value(self.name,100)
        Money(0,self.currency,self.currency_exponent)
        if self.account_type not in {"checking","savings","credit_card","loan","other"} or self.ownership not in {"individual","joint","business","unknown"} or self.usage not in {"personal","business","mixed","unknown"}:
            raise FinancialValidation("Unsupported account metadata")


@dataclass(frozen=True, slots=True)
class SourceFacts:
    source_amount: Money
    source_sign: Literal["debit_negative","debit_positive"]
    transaction_date: date
    status: Literal["pending","posted","removed"] = "posted"
    merchant_name: str | None = None
    provider_category: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.source_amount,Money) or self.source_sign not in {"debit_negative","debit_positive"} or type(self.transaction_date) is not date or self.status not in {"pending","posted","removed"}:
            raise FinancialValidation("Invalid source facts")
        text_value(self.merchant_name,200,True)
        text_value(self.provider_category,100,True)
        self.normalized()

    def normalized(self) -> Money:
        return Money(self.source_amount.amount_minor if self.source_sign=="debit_negative" else -self.source_amount.amount_minor,self.source_amount.currency,self.source_amount.currency_exponent)

    def to_json(self) -> dict[str, object]:
        return {**self.normalized().to_json(),"source_amount_minor":str(self.source_amount.amount_minor),"source_sign":self.source_sign,
                "transaction_date":self.transaction_date.isoformat(),"status":self.status,"merchant_name":self.merchant_name,"provider_category":self.provider_category}


@dataclass(frozen=True, slots=True)
class Allocation:
    workspace_id: UUID
    amount: Money
    purpose: Literal["personal","business","unknown"] = "unknown"

    def __post_init__(self) -> None:
        if not isinstance(self.workspace_id,UUID) or not isinstance(self.amount,Money) or self.purpose not in {"personal","business","unknown"}:
            raise FinancialValidation("Invalid allocation")

    def to_json(self) -> dict[str, object]:
        return {"workspace_id":str(self.workspace_id),**self.amount.to_json(),"purpose":self.purpose}


def validate_allocations(source: Money, entries: tuple[Allocation,...]) -> None:
    if not 1<=len(entries)<=100:
        raise FinancialValidation("Allocation set size is invalid")
    for entry in entries:
        source.compatible(entry.amount)
        if source.amount_minor and (entry.amount.amount_minor==0 or (entry.amount.amount_minor<0)!=(source.amount_minor<0)):
            raise FinancialValidation("Allocation sign is incompatible")
        if source.amount_minor==0 and (len(entries)!=1 or entry.amount.amount_minor!=0):
            raise FinancialValidation("Zero source requires one zero allocation")
    if sum(entry.amount.amount_minor for entry in entries)!=source.amount_minor:
        raise FinancialValidation("Allocations must conserve source amount")


@dataclass(frozen=True, slots=True)
class ClassificationInput:
    purpose: Purpose = "unknown"
    category: str | None = None
    economic_type: EconomicType = "unknown"
    tax_review_status: TaxReview = "not_reviewed"

    def __post_init__(self) -> None:
        text_value(self.category,100,True)
        if self.purpose not in {"personal","business","mixed","transfer","unknown"} or self.economic_type not in {"income","expense","transfer","refund","financing","credit_card_repayment","owner_related","unknown"} or self.tax_review_status not in {"not_reviewed","candidate","excluded","professional_review_needed"}:
            raise FinancialValidation("Unsupported classification")


def validate_confidence(value: Decimal | None) -> None:
    if value is not None and (type(value) is not Decimal or not value.is_finite() or not 0<=value<=1):
        raise FinancialValidation("Confidence requires known exact bounded precision")
    if value is not None:
        exponent = value.as_tuple().exponent
        if not isinstance(exponent,int) or exponent < -6:
            raise FinancialValidation("Confidence precision exceeds bounds")


@dataclass(frozen=True, slots=True)
class BalanceInput:
    current: Money | None
    available: Money | None
    credit_limit: Money | None = None
    available_credit: Money | None = None
    observed_at: datetime | None = None

    def __post_init__(self) -> None:
        values=[value for value in (self.current,self.available,self.credit_limit,self.available_credit) if value is not None]
        for value in values:
            if not isinstance(value,Money):
                raise FinancialValidation("Balance requires exact money or unknown")
            values[0].compatible(value)
        if self.credit_limit is not None and self.credit_limit.amount_minor<0:
            raise FinancialValidation("Credit limit cannot be negative")
        if self.observed_at is not None and (not isinstance(self.observed_at,datetime) or self.observed_at.tzinfo is None or self.observed_at.utcoffset() is None):
            raise FinancialValidation("Observation time requires a timezone")
