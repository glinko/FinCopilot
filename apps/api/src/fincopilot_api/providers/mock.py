"""Deterministic, process-local fake. No HTTP client, SDK, secrets or endpoint."""

import json
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from hashlib import sha256
from uuid import NAMESPACE_URL, uuid5

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import AccountInput, BalanceInput, SourceFacts, text_value
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.quality import aware

from fincopilot_api.providers.contracts import (
    Capabilities,
    Connection,
    ConnectionSession,
    Enrichment,
    EnrichmentResult,
    ErrorCode,
    Page,
    PageRequest,
    Profile,
    ProviderBalance,
    ProviderContext,
    ProviderError,
    ProviderTransaction,
    Support,
    SyncBatch,
    SyncRequest,
)

OBSERVED = datetime(2026, 11, 25, 12, tzinfo=timezone.utc)
DAY = date(2026, 11, 25)


@dataclass(frozen=True)
class MockScenario:
    missing_balance: bool = False
    enrichment_unavailable: bool = False
    temporarily_unavailable: bool = False


@dataclass(frozen=True)
class MockDataset:
    """Explicit finite synthetic source; never inferred from local database rows."""

    transactions: tuple[ProviderTransaction, ...]
    start: date
    end_exclusive: date
    observed_at: datetime

    def __post_init__(self) -> None:
        if (
            type(self.transactions) is not tuple
            or len(self.transactions) > 100
            or type(self.start) is not date
            or type(self.end_exclusive) is not date
            or not 0 < (self.end_exclusive - self.start).days <= 3660
        ):
            raise FinancialValidation("Invalid finite synthetic dataset")
        aware(self.observed_at)
        identities = set()
        for row in self.transactions:
            if not isinstance(row, ProviderTransaction):
                raise FinancialValidation("Invalid synthetic source record")
            identity = (row.account_id, row.external_id)
            if (
                identity in identities
                or row.account_id not in {"cash", "euro"}
                or row.facts.source_amount.currency
                != {"cash": "USD", "euro": "EUR"}[row.account_id]
                or row.facts.source_amount.currency_exponent != 2
                or not self.start <= row.facts.transaction_date < self.end_exclusive
            ):
                raise FinancialValidation("Invalid synthetic source inventory or interval")
            identities.add(identity)

    @property
    def snapshot_ref(self) -> str:
        content = [
            self.start.isoformat(),
            self.end_exclusive.isoformat(),
            self.observed_at.isoformat(),
            [[r.account_id, r.external_id, r.facts.to_json()] for r in self.transactions],
        ]
        return (
            "mock-finite-v1-"
            + sha256(
                json.dumps(content, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest()
        )


class MockProvider:
    def __init__(
        self, scenario: MockScenario = MockScenario(), *, dataset: MockDataset | None = None
    ):
        if dataset is not None and type(dataset) is not MockDataset:
            raise FinancialValidation("Invalid synthetic source configuration")
        self.scenario = scenario
        self._dataset = dataset
        self._profiles: dict[str, dict[str, Connection]] = {}
        self._deleted: set[str] = set()

    def _id(self, context: ProviderContext, kind: str, reference: str = "") -> str:
        ns = context.namespace
        if ns.provider != "mock" or ns.environment != "synthetic":
            raise ProviderError(ErrorCode.DENIED)
        return (
            "mock-"
            + uuid5(
                NAMESPACE_URL,
                ":".join(
                    (
                        str(ns.tenant_id),
                        str(ns.namespace_id),
                        ns.provider,
                        ns.environment,
                        ns.configuration_ref,
                        str(context.actor_id),
                        kind,
                        reference,
                    )
                ),
            ).hex
        )

    def _profile(self, context: ProviderContext) -> dict[str, Connection]:
        profile = self._id(context, "profile")
        if profile in self._deleted:
            raise ProviderError(ErrorCode.DISCONNECTED)
        if profile not in self._profiles:
            raise ProviderError(ErrorCode.DENIED)
        return self._profiles[profile]

    def _connection(self, context: ProviderContext, connection_id: str) -> Connection:
        row = self._profile(context).get(connection_id)
        if row is None:
            raise ProviderError(ErrorCode.DENIED)
        if row.status != "connected":
            raise ProviderError(ErrorCode.DISCONNECTED)
        if self.scenario.temporarily_unavailable:
            raise ProviderError(ErrorCode.UNAVAILABLE)
        return row

    async def get_capabilities(self) -> Capabilities:
        yes, no = Support.SUPPORTED, Support.UNSUPPORTED
        return Capabilities(yes, yes, yes, yes, yes, yes, no, yes, yes, yes, "bounded_snapshot", 1)

    async def create_profile(self, context: ProviderContext) -> Profile:
        profile = self._id(context, "profile")
        if profile in self._deleted:
            raise ProviderError(ErrorCode.DISCONNECTED)
        self._profiles.setdefault(profile, {})
        return Profile(profile)

    async def create_connection_session(
        self,
        context: ProviderContext,
        reference: str,
    ) -> ConnectionSession:
        text_value(reference, 128)
        rows = self._profile(context)
        identifier = self._id(context, "connection", reference)
        if identifier not in rows:
            if len(rows) >= 100:
                raise ProviderError(ErrorCode.INVALID_REQUEST)
            rows[identifier] = Connection(identifier, self._id(context, "profile"), "connected")
        elif rows[identifier].status != "connected":
            raise ProviderError(ErrorCode.DISCONNECTED)
        return ConnectionSession(self._id(context, "session", reference), rows[identifier])

    def _offset(self, context: ProviderContext, key: str, page: PageRequest, size: int) -> int:
        if page.token is None:
            return 0
        for offset in range(1, size):
            if page.token == self._id(context, "page", f"{key}:{offset}"):
                return offset
        raise ProviderError(ErrorCode.INVALID_REQUEST)

    async def get_connections(
        self,
        context: ProviderContext,
        page: PageRequest,
    ) -> Page[Connection]:
        rows = tuple(sorted(self._profile(context).values(), key=lambda item: item.external_id))
        offset = self._offset(context, "connections", page, len(rows))
        end = offset + page.limit
        token = self._id(context, "page", f"connections:{end}") if end < len(rows) else None
        return Page(rows[offset:end], token)

    async def get_accounts(
        self,
        context: ProviderContext,
        connection_id: str,
    ) -> tuple[AccountInput, ...]:
        self._connection(context, connection_id)
        # Deliberately reused upstream account IDs: canonical connection scope
        # must keep independent links, actors, configurations and tenants apart.
        return (
            AccountInput("cash", "Synthetic USD cash", "USD", 2, "checking"),
            AccountInput("euro", "Synthetic EUR cash", "EUR", 2, "checking"),
        )

    async def get_balances(
        self,
        context: ProviderContext,
        connection_id: str,
    ) -> tuple[ProviderBalance, ...]:
        self._connection(context, connection_id)
        current = None if self.scenario.missing_balance else Money(9007199254740993, "USD", 2)
        return (
            ProviderBalance(
                "cash", "mock-balance-v1", BalanceInput(current, None, observed_at=OBSERVED)
            ),
            ProviderBalance("euro", "mock-balance-v1", BalanceInput(None, None)),
        )

    async def sync_transactions(self, context: ProviderContext, request: SyncRequest) -> SyncBatch:
        self._connection(context, request.connection_id)
        if request.checkpoint is not None:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        rows: tuple[ProviderTransaction, ...] = (
            ProviderTransaction(
                "cash",
                "purchase",
                SourceFacts(
                    Money(-120000, "USD", 2),
                    "debit_negative",
                    DAY,
                    merchant_name="Synthetic equipment",
                ),
            ),
            ProviderTransaction(
                "cash",
                "refund",
                SourceFacts(Money(1500, "USD", 2), "debit_negative", DAY),
                Enrichment("available", "mock_intermediary", "refund"),
            ),
            ProviderTransaction(
                "euro", "purchase", SourceFacts(Money(3300, "EUR", 2), "debit_positive", DAY)
            ),
        )
        snapshot_ref = "mock-snapshot-v1"
        history_start, history_end, observed_at = DAY, DAY, OBSERVED
        if self._dataset is not None:
            from datetime import timedelta

            rows = self._dataset.transactions
            snapshot_ref = self._dataset.snapshot_ref
            history_start = self._dataset.start
            history_end = self._dataset.end_exclusive - timedelta(days=1)
            observed_at = self._dataset.observed_at
        key = (
            request.connection_id + ":" + ("snapshot-v1" if self._dataset is None else snapshot_ref)
        )
        offset = self._offset(context, key, request.page, len(rows))
        end = offset + request.page.limit
        token = self._id(context, "page", f"{key}:{end}") if end < len(rows) else None
        return SyncBatch(
            "bounded_snapshot",
            rows[offset:end],
            snapshot_ref,
            token,
            None,
            history_start,
            history_end,
            observed_at,
        )

    async def refresh_connection(self, context: ProviderContext, connection_id: str) -> None:
        self._connection(context, connection_id)
        raise ProviderError(ErrorCode.UNSUPPORTED)

    async def disconnect(self, context: ProviderContext, connection_id: str) -> Connection:
        rows = self._profile(context)
        if connection_id not in rows:
            raise ProviderError(ErrorCode.DENIED)
        if rows[connection_id].status == "connected":
            rows[connection_id] = replace(rows[connection_id], status="disconnected")
        return rows[connection_id]

    async def revoke(self, context: ProviderContext, connection_id: str) -> Connection:
        self._connection(context, connection_id)
        row = replace(self._profile(context)[connection_id], status="revoked")
        self._profile(context)[connection_id] = row
        return row

    async def delete_profile(self, context: ProviderContext) -> None:
        profile = self._id(context, "profile")
        if profile not in self._deleted:
            self._profile(context)
            del self._profiles[profile]
            self._deleted.add(profile)

    async def enrich_transactions(
        self,
        context: ProviderContext,
        connection_id: str,
        transactions: tuple[ProviderTransaction, ...],
    ) -> tuple[EnrichmentResult, ...]:
        self._connection(context, connection_id)
        if len(transactions) > 100:
            raise ProviderError(ErrorCode.INVALID_REQUEST)
        # Already enriched by an intermediary: never issue a second enrichment.
        return tuple(
            EnrichmentResult(
                item.account_id,
                item.external_id,
                item.enrichment
                or Enrichment(
                    "unavailable" if self.scenario.enrichment_unavailable else "pending",
                    "mock_enrichment",
                ),
            )
            for item in transactions
        )

    async def get_available_categories(self, context: ProviderContext) -> tuple[str, ...]:
        self._profile(context)
        return ("refund",)

    async def get_profile_insights(self, context: ProviderContext) -> tuple[str, ...]:
        self._profile(context)
        raise ProviderError(ErrorCode.UNSUPPORTED)
