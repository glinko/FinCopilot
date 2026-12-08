"""Versioned synthetic source timelines, never application-visible expected answers.

Stage/fault controls are explicit operator/test inputs. They do not repair a bank
authorization, grant consent, map an account, select a canonical source or change
the existing gateway/worker authority. Only mock/synthetic contexts are accepted.
"""

import hashlib
import json
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from typing import Literal

from fincopilot_financial_domain.models import AccountInput, SourceFacts
from fincopilot_financial_domain.money import Money

from fincopilot_api.providers.contracts import (
    Enrichment,
    EnrichmentResult,
    ErrorCode,
    ProviderContext,
    ProviderError,
    ProviderTransaction,
    SyncBatch,
    SyncRequest,
)
from fincopilot_api.providers.mock import MockProvider

VERSION = "scenario-v1"
SCENARIOS = (
    "normal_sync",
    "delayed_delivery",
    "duplicate_webhook",
    "out_of_order_events",
    "pending_replacement",
    "amount_correction",
    "explicit_removal",
    "expired_authorization",
    "rate_limit",
    "partial_page_failure",
    "account_reference_change",
    "delayed_enrichment",
    "revoked_during_sync",
    "multi_provider_duplicate",
    "cross_workspace_attempt",
)


@dataclass(frozen=True, slots=True)
class ScenarioConfig:
    scenario: int
    seed: int
    reference_date: date
    records: int = 1
    version: str = VERSION

    def __post_init__(self) -> None:
        if (
            type(self.scenario) is not int
            or not 1 <= self.scenario <= len(SCENARIOS)
            or type(self.seed) is not int
            or not 0 <= self.seed <= 2147483647
            or type(self.reference_date) is not date
            or not 2000 <= self.reference_date.year <= 2100
            or type(self.records) is not int
            or not 1 <= self.records <= 10000
            or (self.scenario != 1 and self.records != 1)
            or self.version != VERSION
        ):
            raise ValueError("Invalid bounded synthetic scenario")

    @property
    def key(self) -> str:
        return hashlib.sha256(
            json.dumps(
                [
                    self.version,
                    self.scenario,
                    self.seed,
                    self.reference_date.isoformat(),
                    self.records,
                ]
            ).encode("ascii")
        ).hexdigest()


def source_rows(config: ScenarioConfig, stage: int = 0) -> tuple[ProviderTransaction, ...]:
    """Source records only. The independent oracle is kept under tests/evaluation."""
    if type(stage) is not int or stage < 0 or stage >= stage_count(config):
        raise ValueError("Unknown synthetic source stage")
    amount = -1000 - config.seed % 100
    account = "cash-renamed" if config.scenario == 11 and stage else "cash"

    def row(
        identity: str,
        value: int = amount,
        state: Literal["posted", "pending", "removed"] = "posted",
    ) -> ProviderTransaction:
        return ProviderTransaction(
            account,
            identity,
            SourceFacts(
                Money(value, "USD", 2),
                "debit_negative",
                config.reference_date,
                status=state,
                merchant_name="Synthetic scenario merchant",
            ),
        )

    if config.scenario == 1:
        # Distinct opaque source IDs preserve genuine identical purchases. Values
        # are integer-only and signed; the golden fixture pins their exact result.
        return tuple(
            row(
                hashlib.sha256(f"{config.key}:{index}".encode("ascii")).hexdigest()[:32],
                1000 + config.seed % 100 + index % 89
                if index % 5 == 0
                else -100 - config.seed % 100 - index % 997,
            )
            for index in range(config.records)
        )
    if config.scenario == 2 and not stage:
        return ()
    if config.scenario == 5:
        return (
            row(
                "pending" if not stage else "posted",
                amount if not stage else amount - 250,
                "pending" if not stage else "posted",
            ),
        )
    if config.scenario in {4, 6}:
        return (row("primary", amount if not stage else amount - 250),)
    if config.scenario == 7:
        return () if stage == 1 else (row("primary", state="removed" if stage == 2 else "posted"),)
    if config.scenario == 10:
        return (row("primary"), row("second", -2000 - config.seed % 100))
    return (row("primary"),)


def stage_count(config: ScenarioConfig) -> int:
    return 3 if config.scenario == 7 else 2 if config.scenario in {2, 4, 5, 6, 11, 12} else 1


def canonical_source(config: ScenarioConfig, stage: int = 0) -> bytes:
    return json.dumps(
        [
            {
                "account_id": row.account_id,
                "external_id": row.external_id,
                "facts": row.facts.to_json(),
            }
            for row in source_rows(config, stage)
        ],
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")


class ScenarioFailure(ProviderError):
    def __init__(self, code: ErrorCode, retry_after_seconds: int = 5):
        self.retry_after_seconds = retry_after_seconds
        super().__init__(code)


class ScenarioProvider(MockProvider):
    """The accepted Mock lifecycle/namespace rules with finite source timelines.

    No socket, timer, sleep, global random state or external SDK is used. A fresh
    instance replays identically. There is no default registry activation.
    """

    def __init__(self, config: ScenarioConfig):
        super().__init__()
        self.config = config
        self.stage = 0
        self.fault_active = True
        self._rows = tuple(source_rows(config, stage) for stage in range(stage_count(config)))

    def advance(self) -> None:
        if self.stage + 1 >= stage_count(self.config):
            raise ValueError("No further synthetic stage")
        self.stage += 1

    def recover(self) -> None:
        """Release source fault only; every later call still checks its context."""
        self.fault_active = False

    async def get_accounts(
        self, context: ProviderContext, connection_id: str
    ) -> tuple[AccountInput, ...]:
        accounts = await super().get_accounts(context, connection_id)
        return tuple(
            replace(item, external_id="cash-renamed")
            if self.config.scenario == 11 and self.stage and item.external_id == "cash"
            else item
            for item in accounts
        )

    async def sync_transactions(self, context: ProviderContext, request: SyncRequest) -> SyncBatch:
        self._connection(context, request.connection_id)
        if request.checkpoint is not None:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        rows = self._rows[self.stage]
        key = f"{request.connection_id}:{self.config.key}:{self.stage}"
        offset = self._offset(context, key, request.page, len(rows))
        if self.fault_active:
            if self.config.scenario == 8:
                raise ScenarioFailure(ErrorCode.DISCONNECTED)
            if self.config.scenario == 9:
                raise ScenarioFailure(ErrorCode.UNAVAILABLE, 37)
            if self.config.scenario == 10 and offset:
                raise ScenarioFailure(ErrorCode.UNAVAILABLE)
        end = offset + request.page.limit
        token = self._id(context, "page", f"{key}:{end}") if end < len(rows) else None
        return SyncBatch(
            "bounded_snapshot",
            rows[offset:end],
            f"{VERSION}-{self.config.key[:32]}-{self.stage}",
            token,
            None,
            self.config.reference_date,
            self.config.reference_date,
            datetime.combine(self.config.reference_date, datetime.min.time(), timezone.utc),
        )

    async def enrich_transactions(
        self,
        context: ProviderContext,
        connection_id: str,
        transactions: tuple[ProviderTransaction, ...],
    ) -> tuple[EnrichmentResult, ...]:
        self._connection(context, connection_id)
        if len(transactions) > 100:
            raise ProviderError(ErrorCode.INVALID_REQUEST)
        if self.config.scenario == 12 and not self.stage:
            raise ScenarioFailure(ErrorCode.UNAVAILABLE)
        return tuple(
            EnrichmentResult(
                row.account_id,
                row.external_id,
                Enrichment("available", "mock_intermediary", "synthetic_provider_category"),
            )
            for row in transactions
        )
