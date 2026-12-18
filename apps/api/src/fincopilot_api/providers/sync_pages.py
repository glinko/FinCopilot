"""Source adapters for the initial/history executor; no token issuance or routing."""

from fincopilot_api.balance_sync import BalanceScope
from fincopilot_api.enrichment import EnrichmentResult, EnrichmentScope
from fincopilot_api.initial_sync import BankPage, SyncClaim
from fincopilot_api.providers.contracts import ProviderBalance
from fincopilot_api.providers.quiltt import (
    Account,
    ProfileSession,
    QuilttClient,
    QuilttSchemaUnavailable,
    ServerProfile,
    Transaction,
)
from fincopilot_api.worker.store import TerminalFailure


class QuilttBankReader:
    """Caller owns the existing server-only session lifetime and cleanup boundary."""

    def __init__(self, client: QuilttClient, session: ProfileSession | ServerProfile):
        self._client = client
        self._session = session

    async def fetch(self, claim: SyncClaim, cursor: str | None) -> BankPage:
        await check_inventory(self._client, self._session, claim)
        page = await self._client.bank_transaction_page(self._session, cursor)
        return BankPage(page.rows, page.page_info.end_cursor if page.page_info.has_next else None)


async def check_inventory(
    client: QuilttClient,
    session: ProfileSession | ServerProfile,
    claim: SyncClaim | BalanceScope | EnrichmentScope,
) -> None:
    if (
        (claim.adapter, claim.environment) != ("quiltt", "sandbox")
        or claim.profile_id != session.profile_id
        or claim.configuration_ref != session.configuration_ref
        or claim.connectivity_origin != client.config.expected_connectivity_origin.lower()
    ):
        raise TerminalFailure("reader_scope_denied")
    # Profile-wide facts require an exact single-Owner inventory before reading.
    pin = client.config.reviewed_sandbox
    if pin and (pin.tenant_id != claim.tenant or pin.configuration_id != claim.configuration_id):
        raise TerminalFailure("reader_scope_denied")
    snapshot = await client.connector_snapshot(session)
    expected = {(item.connection, item.account) for item in claim.inventory}
    actual = {(item.connection.id, item.id) for item in snapshot.accounts}
    allowed_status = {"SYNCED", "SYNCING"} if pin else {"SYNCED", "SYNCING", "INITIALIZING"}
    if (
        not expected
        or len(expected) != len(claim.inventory)
        or (pin is not None and len(snapshot.connections) != 1)
        or actual != expected
        or len(actual) != len(snapshot.accounts)
        or {item.id for item in snapshot.connections} != {item[0] for item in expected}
        or any(item.status not in allowed_status for item in snapshot.connections)
    ):
        raise TerminalFailure("profile_inventory_changed")


class QuilttBalanceReader:
    def __init__(self, client: QuilttClient, session: ProfileSession | ServerProfile):
        self._client, self._session = client, session

    async def fetch(self, scope: BalanceScope) -> tuple[Account | ProviderBalance, ...]:
        await check_inventory(self._client, self._session, scope)
        rows = await self._client.accounts(self._session)
        if {a.id for a in rows} != {a.account for a in scope.inventory}:
            raise TerminalFailure("profile_inventory_changed")
        return rows


class QuilttEnrichmentReader:
    def __init__(self, client: QuilttClient, session: ProfileSession | ServerProfile):
        self._client, self._session = client, session

    async def fetch(self, scope: EnrichmentScope) -> Transaction | EnrichmentResult | None:
        await check_inventory(self._client, self._session, scope)
        try:
            await self._client.verify_schema()
        except QuilttSchemaUnavailable:
            return EnrichmentResult(status="unsupported", reason="schema_unsupported")
        return await self._client.enrichment_transaction(self._session, scope.external_id)
