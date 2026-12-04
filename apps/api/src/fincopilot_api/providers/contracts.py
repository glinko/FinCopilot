"""Provider-neutral contracts. Handles identify data; the gateway authorizes it."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Generic, Literal, Protocol, TypeVar
from uuid import UUID

from fincopilot_financial_domain.models import (
    AccountInput,
    BalanceInput,
    SourceFacts,
    text_value,
    validate_confidence,
)

from fincopilot_api.provider_namespace import NamespaceIdentity


class ErrorCode(StrEnum):
    DENIED = "denied"
    UNSUPPORTED = "unsupported"
    UNAVAILABLE = "temporarily_unavailable"
    INVALID_REQUEST = "invalid_request"
    INVALID_RESPONSE = "invalid_response"
    DISCONNECTED = "disconnected"


class ProviderError(Exception):
    """Sanitized error: never attach upstream messages, credentials or payloads."""

    def __init__(self, code: ErrorCode):
        self.code = code
        super().__init__(code.value)


class Support(StrEnum):
    SUPPORTED = "supported"
    UNSUPPORTED = "unsupported"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Capabilities:
    profile_creation: Support
    connection_sessions: Support
    discovery: Support
    accounts: Support
    balances: Support
    transactions: Support
    refresh: Support
    disconnect: Support
    profile_deletion: Support
    enrichment: Support
    sync_mode: Literal["bounded_snapshot", "incremental", "unknown"]
    max_history_days: int | None  # None means unknown, never unlimited.


@dataclass(frozen=True)
class ProviderContext:
    """Server-created context after source authorization; never a client DTO.

    The mock maps this explicit tuple to a synthetic profile. A real provider's
    profile/consent mapping must be verified separately, not copied from the mock.
    """

    namespace: NamespaceIdentity
    actor_id: UUID


@dataclass(frozen=True)
class Profile:
    external_id: str

    def __post_init__(self) -> None:
        text_value(self.external_id, 128)


@dataclass(frozen=True)
class Connection:
    external_id: str
    profile_id: str
    status: Literal["connected", "disconnected", "revoked"]

    def __post_init__(self) -> None:
        text_value(self.external_id, 128)
        text_value(self.profile_id, 128)
        if self.status not in {"connected", "disconnected", "revoked"}:
            raise ProviderError(ErrorCode.INVALID_RESPONSE)


@dataclass(frozen=True)
class ConnectionSession:
    external_id: str  # Synthetic reference, never an access/session token.
    connection: Connection


@dataclass(frozen=True)
class PageRequest:
    limit: int = 50
    token: str | None = None

    def __post_init__(self) -> None:
        if type(self.limit) is not int or not 1 <= self.limit <= 100:
            raise ProviderError(ErrorCode.INVALID_REQUEST)
        if self.token is not None:
            text_value(self.token, 128)


T = TypeVar("T")


@dataclass(frozen=True)
class Page(Generic[T]):
    items: tuple[T, ...]
    next_page: str | None = None


@dataclass(frozen=True)
class ProviderBalance:
    account_id: str
    snapshot_ref: str
    value: BalanceInput

    def __post_init__(self) -> None:
        text_value(self.account_id, 128)
        text_value(self.snapshot_ref, 128)
        if not isinstance(self.value, BalanceInput):
            raise ProviderError(ErrorCode.INVALID_RESPONSE)


@dataclass(frozen=True)
class Enrichment:
    status: Literal["available", "pending", "unavailable", "unsupported"]
    provenance: str
    category: str | None = None
    confidence: Decimal | None = None

    def __post_init__(self) -> None:
        text_value(self.provenance, 100)
        text_value(self.category, 100, True)
        validate_confidence(self.confidence)
        if self.status not in {"available", "pending", "unavailable", "unsupported"}:
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        if self.status != "available" and (self.category is not None or self.confidence is not None):
            raise ProviderError(ErrorCode.INVALID_RESPONSE)


@dataclass(frozen=True)
class ProviderTransaction:
    account_id: str
    external_id: str
    facts: SourceFacts  # Includes explicit removed status; no guessed tombstones.
    enrichment: Enrichment | None = None

    def __post_init__(self) -> None:
        text_value(self.account_id, 128)
        text_value(self.external_id, 128)
        if not isinstance(self.facts, SourceFacts):
            raise ProviderError(ErrorCode.INVALID_RESPONSE)


@dataclass(frozen=True)
class SyncRequest:
    connection_id: str
    page: PageRequest = PageRequest()
    checkpoint: str | None = None

    def __post_init__(self) -> None:
        text_value(self.connection_id, 128)
        if self.checkpoint is not None:
            text_value(self.checkpoint, 128)


@dataclass(frozen=True)
class SyncBatch:
    mode: Literal["bounded_snapshot", "incremental"]
    transactions: tuple[ProviderTransaction, ...]
    snapshot_ref: str
    next_page: str | None
    next_checkpoint: str | None
    history_start: date | None
    history_end: date | None
    observed_at: datetime | None
    # A completed bounded snapshot covers only the declared interval. Absence is
    # not removal. Page continuation is NOT a committed incremental checkpoint.

    def __post_init__(self) -> None:
        text_value(self.snapshot_ref, 128)
        text_value(self.next_page, 128, True)
        text_value(self.next_checkpoint, 128, True)
        if self.mode not in {"bounded_snapshot", "incremental"} or len(self.transactions) > 100:
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        if any(value is not None and type(value) is not date
               for value in (self.history_start, self.history_end)):
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        if (self.history_start is not None and self.history_end is not None
                and self.history_start > self.history_end):
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        if self.observed_at is not None and (
            not isinstance(self.observed_at, datetime) or self.observed_at.utcoffset() is None
        ):
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        for item in self.transactions:
            if not isinstance(item, ProviderTransaction):
                raise ProviderError(ErrorCode.INVALID_RESPONSE)
            if (self.history_start is not None and item.facts.transaction_date < self.history_start
                    or self.history_end is not None and item.facts.transaction_date > self.history_end):
                raise ProviderError(ErrorCode.INVALID_RESPONSE)


@dataclass(frozen=True)
class EnrichmentResult:
    account_id: str
    transaction_id: str
    enrichment: Enrichment


class FinancialDataProvider(Protocol):
    async def get_capabilities(self) -> Capabilities: ...
    async def create_profile(self, context: ProviderContext) -> Profile: ...
    async def create_connection_session(
        self, context: ProviderContext, reference: str,
    ) -> ConnectionSession: ...
    async def get_connections(
        self, context: ProviderContext, page: PageRequest,
    ) -> Page[Connection]: ...
    async def get_accounts(
        self, context: ProviderContext, connection_id: str,
    ) -> tuple[AccountInput, ...]: ...
    async def get_balances(
        self, context: ProviderContext, connection_id: str,
    ) -> tuple[ProviderBalance, ...]: ...
    async def sync_transactions(self, context: ProviderContext, request: SyncRequest) -> SyncBatch: ...
    async def refresh_connection(self, context: ProviderContext, connection_id: str) -> None: ...
    async def disconnect(self, context: ProviderContext, connection_id: str) -> Connection: ...
    async def delete_profile(self, context: ProviderContext) -> None: ...


class TransactionEnrichmentProvider(Protocol):
    async def enrich_transactions(
        self, context: ProviderContext, connection_id: str,
        transactions: tuple[ProviderTransaction, ...],
    ) -> tuple[EnrichmentResult, ...]: ...
    async def get_available_categories(self, context: ProviderContext) -> tuple[str, ...]: ...
    async def get_profile_insights(self, context: ProviderContext) -> tuple[str, ...]: ...
