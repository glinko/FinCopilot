"""Source adapters for the initial/history executor; no token issuance or routing."""

from fincopilot_api.initial_sync import BankPage, SyncClaim
from fincopilot_api.providers.quiltt import ProfileSession, QuilttClient, ServerProfile
from fincopilot_api.worker.store import TerminalFailure


class QuilttBankReader:
    """Caller owns the existing server-only session lifetime and cleanup boundary."""

    def __init__(self, client: QuilttClient, session: ProfileSession | ServerProfile):
        self._client = client
        self._session = session

    async def fetch(self, claim: SyncClaim, cursor: str | None) -> BankPage:
        if (
            (claim.adapter, claim.environment) != ("quiltt", "sandbox")
            or claim.profile_id != self._session.profile_id
            or claim.configuration_ref != self._session.configuration_ref
        ):
            raise TerminalFailure("reader_scope_denied")
        # The token is Profile-wide: do not fetch bank facts for an unknown or
        # newly expanded inventory, even though only mapped accounts can commit.
        snapshot = await self._client.connector_snapshot(self._session)
        expected = {(item.connection, item.account) for item in claim.inventory}
        actual = {(item.connection.id, item.id) for item in snapshot.accounts}
        if (
            not expected
            or actual != expected
            or len(actual) != len(snapshot.accounts)
            or {item.id for item in snapshot.connections} != {item[0] for item in expected}
            or any(
                item.status not in {"SYNCED", "SYNCING", "INITIALIZING"}
                for item in snapshot.connections
            )
        ):
            raise TerminalFailure("profile_inventory_changed")
        page = await self._client.bank_transaction_page(self._session, cursor)
        return BankPage(page.rows, page.page_info.end_cursor if page.page_info.has_next else None)
