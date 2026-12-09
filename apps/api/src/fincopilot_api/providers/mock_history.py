"""Explicit actual Mock finite-source bridge; no hosted capability or default route."""

import hashlib
import json
from datetime import timedelta

from fincopilot_financial_domain.history_coverage import HistoryAccountCount, HistoryAttestation
from fincopilot_financial_domain.models import AccountInput

from fincopilot_api.initial_sync import BankPage, SyncClaim
from fincopilot_api.providers.contracts import (
    PageRequest,
    ProviderContext,
    ProviderTransaction,
    SyncBatch,
    SyncRequest,
)
from fincopilot_api.providers.mock import MockProvider
from fincopilot_api.worker.store import TerminalFailure


def source_key(value: ProviderTransaction) -> str:
    return json.dumps(
        [value.account_id, value.external_id, value.facts.to_json()],
        sort_keys=True,
        separators=(",", ":"),
    )


class MockHistoryReader:
    def __init__(
        self,
        provider: MockProvider,
        context: ProviderContext,
        connection_id: str,
        profile_id: str,
        page_limit: int = 50,
    ):
        # Subclass/custom/Sandbox payloads cannot acquire this source capability.
        if (
            type(provider) is not MockProvider
            or type(page_limit) is not int
            or not 1 <= page_limit <= 100
        ):
            raise TerminalFailure("reader_configuration_denied")
        self.provider, self.context = provider, context
        self.connection_id, self.profile_id, self.page_limit = connection_id, profile_id, page_limit

    async def fetch(self, claim: SyncClaim, cursor: str | None) -> BankPage:
        namespace = self.context.namespace
        if (
            (claim.adapter, claim.environment) != ("mock", "synthetic")
            or (namespace.provider, namespace.environment) != ("mock", "synthetic")
            or claim.tenant != namespace.tenant_id
            or claim.namespace != namespace.namespace_id
            or claim.configuration_ref != namespace.configuration_ref
            or claim.profile_id != self.profile_id
        ):
            raise TerminalFailure("reader_scope_denied")
        connections = await self.provider.get_connections(self.context, PageRequest(100))
        if connections.next_page is not None or {row.external_id for row in connections.items} != {
            row.connection for row in claim.inventory
        }:
            raise TerminalFailure("profile_inventory_changed")
        inventory: set[tuple[str, str]] = set()
        target_accounts: tuple[AccountInput, ...] = ()
        for connection in connections.items:
            if connection.profile_id != self.profile_id:
                raise TerminalFailure("reader_scope_denied")
            accounts = await self.provider.get_accounts(self.context, connection.external_id)
            inventory.update((connection.external_id, account.external_id) for account in accounts)
            if connection.external_id == self.connection_id:
                target_accounts = accounts
        if inventory != {(value.connection, value.account) for value in claim.inventory} or {
            (value.external_id, value.currency, value.currency_exponent)
            for value in target_accounts
        } != {(value.external_id, value.currency, value.exponent) for value in claim.accounts}:
            raise TerminalFailure("profile_inventory_changed")
        # Exact Mock v1 is finite and has at most100 source rows. The probe is
        # actual source data, not a test oracle or an inferred transaction range.
        full = await self.provider.sync_transactions(
            self.context, SyncRequest(self.connection_id, PageRequest(100))
        )
        page = await self.provider.sync_transactions(
            self.context, SyncRequest(self.connection_id, PageRequest(self.page_limit, cursor))
        )
        attestation = self.attest(full, page, target_accounts)
        return BankPage(page.transactions, page.next_page, attestation)

    @staticmethod
    def attest(
        full: SyncBatch, page: SyncBatch, accounts: tuple[AccountInput, ...]
    ) -> HistoryAttestation | None:
        if (
            full.mode != "bounded_snapshot"
            or full.next_page is not None
            or full.next_checkpoint is not None
            or full.history_start is None
            or full.history_end is None
            or full.observed_at is None
        ):
            return None
        if (full.snapshot_ref, full.history_start, full.history_end, full.observed_at) != (
            page.snapshot_ref,
            page.history_start,
            page.history_end,
            page.observed_at,
        ):
            return None
        keys = [source_key(value) for value in full.transactions]
        identities = [(value.account_id, value.external_id) for value in full.transactions]
        if len(set(identities)) != len(identities) or any(
            source_key(value) not in keys for value in page.transactions
        ):
            return None
        counts = tuple(
            HistoryAccountCount(
                account.external_id,
                sum(row.account_id == account.external_id for row in full.transactions),
            )
            for account in accounts
        )
        if sum(value.records for value in counts) != len(full.transactions):
            return None
        return HistoryAttestation(
            hashlib.sha256(full.snapshot_ref.encode()).hexdigest(),
            hashlib.sha256(json.dumps(sorted(keys), separators=(",", ":")).encode()).hexdigest(),
            full.history_start,
            full.history_end + timedelta(days=1),
            full.observed_at,
            counts,
        )
