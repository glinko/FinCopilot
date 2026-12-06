"""Deterministic bank-fact normalization; values and references are not access grants."""

import re
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import StrEnum
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import SourceFacts, text_value
from fincopilot_financial_domain.money import CURRENCIES, Money

RULE_VERSION = "source-normalization-v1"
MAX_PAGE = 100


class PrivateValue:
    __slots__ = ()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(data=suppressed)"

    def __str__(self) -> str:
        return self.__repr__()


@dataclass(frozen=True, slots=True, repr=False)
class SourceScope(PrivateValue):
    tenant_id: UUID
    workspace_id: UUID
    namespace_id: UUID
    connection_id: UUID
    account_id: UUID
    adapter: str
    environment: Literal["synthetic", "sandbox"]
    configuration_ref: str
    external_account_id: str

    def __post_init__(self) -> None:
        if any(
            type(value) is not UUID
            for value in (
                self.tenant_id,
                self.workspace_id,
                self.namespace_id,
                self.connection_id,
                self.account_id,
            )
        ):
            raise FinancialValidation("Invalid normalization scope")
        for value in (self.adapter, self.configuration_ref):
            if type(value) is not str or re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", value) is None:
                raise FinancialValidation("Invalid normalization scope")
        if type(self.environment) is not str or self.environment not in {"synthetic", "sandbox"}:
            raise FinancialValidation("Unsupported normalization environment")
        text_value(self.external_account_id, 128)


@dataclass(frozen=True, slots=True, repr=False)
class NormalizationContext(PrivateValue):
    source: SourceScope
    account_currency: str | None
    account_exponent: int | None
    retrieved_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.source, SourceScope):
            raise FinancialValidation("Invalid normalization context")
        if self.account_currency is not None and type(self.account_currency) is not str:
            raise FinancialValidation("Invalid normalization context")
        if self.account_exponent is not None and type(self.account_exponent) is not int:
            raise FinancialValidation("Invalid normalization context")
        if type(self.retrieved_at) is not datetime or self.retrieved_at.utcoffset() is None:
            raise FinancialValidation("Retrieval time requires an actual timezone-aware timestamp")
        try:
            self.retrieved_at.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            raise FinancialValidation("Retrieval time exceeds bounds") from None


@dataclass(frozen=True, slots=True, repr=False)
class RawTransaction(PrivateValue):
    # Adapters select bank fields only. Unknown external fields are never copied.
    external_id: object
    external_account_id: object
    amount: object
    currency: object
    transaction_date: object
    status: object
    source_sign: object
    amount_unit: object
    schema_version: object
    entry_type: object = None
    currency_exponent: object = None
    description: object = None
    merchant_name: object = None
    provider_category: object = None
    authorized_date: object = None
    authorized_at: object = None
    posted_date: object = None
    posted_at: object = None
    provider_updated_at: object = None
    upstream_provider: object = None


@dataclass(frozen=True, slots=True, repr=False)
class TransactionTimes(PrivateValue):
    authorized_date: date | None
    authorized_at: datetime | None
    posted_date: date | None
    posted_at: datetime | None
    provider_updated_at: datetime | None
    ingested_at: datetime


@dataclass(frozen=True, slots=True, repr=False)
class NormalizedTransaction(PrivateValue):
    source: SourceScope
    external_id: str
    facts: SourceFacts
    entry_type: Literal["debit", "credit"] | None
    description: str | None
    times: TransactionTimes
    upstream_provider: str | None
    source_schema_version: str
    rule_version: str = RULE_VERSION

    @property
    def scoped_key(self) -> tuple[UUID, UUID, str, str, str, UUID, UUID, str]:
        s = self.source
        return (
            s.tenant_id,
            s.namespace_id,
            s.adapter,
            s.environment,
            s.configuration_ref,
            s.connection_id,
            s.account_id,
            self.external_id,
        )


class IssueCode(StrEnum):
    PAYLOAD_BOUNDS = "payload_bounds"
    INVALID_RECORD = "invalid_record"
    INVALID_REFERENCE = "invalid_reference"
    ACCOUNT_MISMATCH = "account_mismatch"
    DUPLICATE_REFERENCE = "duplicate_reference"
    INVALID_FORMAT = "invalid_source_format"
    MISSING_CURRENCY = "missing_currency"
    UNSUPPORTED_CURRENCY = "unsupported_currency"
    ACCOUNT_CURRENCY_UNKNOWN = "account_currency_unknown"
    CURRENCY_MISMATCH = "currency_mismatch"
    EXPONENT_MISMATCH = "exponent_mismatch"
    INVALID_AMOUNT = "invalid_amount"
    INVALID_STATUS = "invalid_status"
    INVALID_DIRECTION = "invalid_direction"
    INVALID_DATE = "invalid_date"
    INVALID_TIMESTAMP = "invalid_timestamp"
    INVALID_TEXT = "invalid_text"


@dataclass(frozen=True, slots=True, repr=False)
class QuarantinedRecord(PrivateValue):
    position: int | None
    external_id: str | None
    reason: IssueCode


@dataclass(frozen=True, slots=True, repr=False)
class NormalizationBatch(PrivateValue):
    context: NormalizationContext
    accepted: tuple[NormalizedTransaction, ...]
    quarantine: tuple[QuarantinedRecord, ...]

    @property
    def has_coverage_gap(self) -> bool:
        return bool(self.quarantine)

    @property
    def history_coverage(self) -> Literal["unknown"]:
        # An entirely valid page still proves no history completeness or deletion.
        return "unknown"


class _Rejected(Exception):
    def __init__(self, reason: IssueCode):
        self.reason = reason
        super().__init__(reason.value)


def _text(value: object, maximum: int, optional: bool = True) -> str | None:
    if value is None and optional:
        return None
    if type(value) is not str:
        raise _Rejected(IssueCode.INVALID_TEXT)
    try:
        text_value(value, maximum)
    except FinancialValidation:
        raise _Rejected(IssueCode.INVALID_TEXT) from None
    return value


def _reference(value: object) -> str | None:
    try:
        return _text(value, 128, False)
    except _Rejected:
        return None


def _date(value: object, optional: bool = True) -> date | None:
    if value is None and optional:
        return None
    if type(value) is date:
        return value
    if type(value) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    # A midnight timestamp is still a timestamp, never silently a date.
    raise _Rejected(IssueCode.INVALID_DATE)


def _instant(value: object) -> datetime | None:
    if value is None:
        return None
    if type(value) is str and len(value) <= 64:
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            raise _Rejected(IssueCode.INVALID_TIMESTAMP) from None
    if type(value) is not datetime or value.utcoffset() is None:
        raise _Rejected(IssueCode.INVALID_TIMESTAMP)
    try:
        return value.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise _Rejected(IssueCode.INVALID_TIMESTAMP) from None


def _normalize(context: NormalizationContext, row: RawTransaction) -> NormalizedTransaction:
    identity = _reference(row.external_id)
    if identity is None or _reference(row.external_account_id) is None:
        raise _Rejected(IssueCode.INVALID_REFERENCE)
    if row.external_account_id != context.source.external_account_id:
        raise _Rejected(IssueCode.ACCOUNT_MISMATCH)
    schema = _text(row.schema_version, 100, False)
    if row.source_sign not in ("debit_negative", "debit_positive") or row.amount_unit not in (
        "major",
        "minor",
    ):
        raise _Rejected(IssueCode.INVALID_FORMAT)
    if row.currency is None:
        raise _Rejected(IssueCode.MISSING_CURRENCY)
    if type(row.currency) is not str or row.currency not in CURRENCIES:
        raise _Rejected(IssueCode.UNSUPPORTED_CURRENCY)
    exponent = CURRENCIES[row.currency]
    if row.currency_exponent is not None and (
        type(row.currency_exponent) is not int or row.currency_exponent != exponent
    ):
        raise _Rejected(IssueCode.EXPONENT_MISMATCH)
    if context.account_currency is None or context.account_exponent is None:
        raise _Rejected(IssueCode.ACCOUNT_CURRENCY_UNKNOWN)
    if (row.currency, exponent) != (context.account_currency, context.account_exponent):
        raise _Rejected(IssueCode.CURRENCY_MISMATCH)
    try:
        if row.amount_unit == "minor":
            if type(row.amount) is not int:
                raise FinancialValidation("Minor units require an integer")
            money = Money(row.amount, row.currency, exponent)
        else:
            amount = row.amount
            if type(amount) is int:
                if amount.bit_length() > 256:
                    raise FinancialValidation("Amount exceeds bounds")
                amount = Decimal(amount)
            if not isinstance(amount, (str, Decimal)) or type(amount) not in (str, Decimal):
                raise FinancialValidation("Exact amount required")
            money = Money.from_major(amount, row.currency, exponent)
        transaction_date = _date(row.transaction_date, False)
        if row.status not in ("pending", "posted", "removed"):
            raise _Rejected(IssueCode.INVALID_STATUS)
        # Literal checks above narrow runtime values; construct exact legacy facts.
        if row.source_sign == "debit_negative":
            sign: Literal["debit_negative", "debit_positive"] = "debit_negative"
        else:
            sign = "debit_positive"
        status: Literal["pending", "posted", "removed"]
        status = (
            "pending"
            if row.status == "pending"
            else "posted"
            if row.status == "posted"
            else "removed"
        )
        assert transaction_date is not None
        facts = SourceFacts(
            money,
            sign,
            transaction_date,
            status,
            _text(row.merchant_name, 200),
            _text(row.provider_category, 100),
        )
        canonical = facts.normalized()
    except FinancialValidation:
        raise _Rejected(IssueCode.INVALID_AMOUNT) from None
    if row.entry_type not in (None, "debit", "credit"):
        raise _Rejected(IssueCode.INVALID_DIRECTION)
    direction: Literal["debit", "credit"] | None
    direction = (
        "debit" if row.entry_type == "debit" else "credit" if row.entry_type == "credit" else None
    )
    if (
        canonical.amount_minor
        and direction is not None
        and ((canonical.amount_minor > 0) != (direction == "credit"))
    ):
        raise _Rejected(IssueCode.INVALID_DIRECTION)
    assert schema is not None
    return NormalizedTransaction(
        context.source,
        identity,
        facts,
        direction,
        _text(row.description, 2000),
        TransactionTimes(
            _date(row.authorized_date),
            _instant(row.authorized_at),
            _date(row.posted_date),
            _instant(row.posted_at),
            _instant(row.provider_updated_at),
            context.retrieved_at.astimezone(timezone.utc),
        ),
        _text(row.upstream_provider, 128),
        schema,
    )


def normalize_page(context: NormalizationContext, rows: object) -> NormalizationBatch:
    """Pure per-account page; quarantine is an internal decision, not durable storage."""
    if not isinstance(context, NormalizationContext):
        raise FinancialValidation("Explicit caller normalization context required")
    if (
        not isinstance(rows, (tuple, list))
        or type(rows) not in (tuple, list)
        or len(rows) > MAX_PAGE
    ):
        return NormalizationBatch(
            context, (), (QuarantinedRecord(None, None, IssueCode.PAYLOAD_BOUNDS),)
        )
    counts = Counter(_reference(r.external_id) for r in rows if isinstance(r, RawTransaction))
    accepted = []
    rejected = []
    for position, row in enumerate(rows):
        identity = _reference(row.external_id) if isinstance(row, RawTransaction) else None
        try:
            if not isinstance(row, RawTransaction):
                raise _Rejected(IssueCode.INVALID_RECORD)
            if identity is not None and counts[identity] > 1:
                raise _Rejected(IssueCode.DUPLICATE_REFERENCE)
            accepted.append(_normalize(context, row))
        except _Rejected as error:
            rejected.append(QuarantinedRecord(position, identity, error.reason))
    return NormalizationBatch(context, tuple(accepted), tuple(rejected))
