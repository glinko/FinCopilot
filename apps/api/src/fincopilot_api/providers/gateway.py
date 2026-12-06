"""Server-only gateway. Recheck DB authorization on every adapter invocation."""

from dataclasses import dataclass
from uuid import UUID

from fincopilot_financial_domain.entities import Connection as CanonicalConnection
from fincopilot_financial_domain.errors import FinancialAccessDenied
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api import finance, privacy
from fincopilot_api.provider_namespace import NamespaceIdentity, NamespaceMapping
from fincopilot_api.providers.contracts import (
    Capabilities,
    Connection,
    EnrichmentResult,
    ErrorCode,
    FinancialDataProvider,
    Page,
    PageRequest,
    ProviderContext,
    ProviderError,
    ProviderTransaction,
    SyncBatch,
    SyncRequest,
    TransactionEnrichmentProvider,
)
from fincopilot_api.providers.profiles import ProfileManager, ProfileRegistry
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import (
    WorkspaceScope,
    authorize_source,
    authorize_workspace,
)


class ProviderRegistry:
    def __init__(self) -> None:
        self.profiles = ProfileRegistry()
        self._providers: dict[tuple[str, str], FinancialDataProvider] = {}
        self._enrichment: dict[tuple[str, str], TransactionEnrichmentProvider] = {}

    def register(
        self,
        provider: str,
        environment: str,
        adapter: FinancialDataProvider,
        enrichment: TransactionEnrichmentProvider | None = None,
    ) -> None:
        if (provider, environment) != ("mock", "synthetic"):
            raise ProviderError(ErrorCode.UNSUPPORTED)
        key = (provider, environment)
        if key in self._providers:
            raise ProviderError(ErrorCode.INVALID_REQUEST)
        self._providers[key] = adapter
        if enrichment is not None:
            self._enrichment[key] = enrichment

    def resolve(self, identity: NamespaceIdentity) -> FinancialDataProvider:
        adapter = self._providers.get((identity.provider, identity.environment))
        if adapter is None:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        return adapter

    def enrichment(self, identity: NamespaceIdentity) -> TransactionEnrichmentProvider:
        adapter = self._enrichment.get((identity.provider, identity.environment))
        if adapter is None:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        return adapter


@dataclass(frozen=True)
class _Binding:
    adapter: FinancialDataProvider
    provider_context: ProviderContext
    workspace_id: UUID
    external_id: str


@dataclass(frozen=True)
class ImportResult:
    connection_id: UUID
    account_ids: tuple[UUID, ...]
    transaction_ids: tuple[UUID, ...]
    snapshot_ref: str


class ProviderGateway:
    def __init__(self, registry: ProviderRegistry):
        self.registry = registry

    def profile_manager(self, factory: async_sessionmaker[AsyncSession]) -> ProfileManager:
        return ProfileManager(factory, self.registry.profiles)

    async def _namespace(
        self,
        context: VerifiedTenantTransaction,
        scope: WorkspaceScope,
        workspace_id: UUID,
        namespace_id: UUID,
    ) -> tuple[FinancialDataProvider, ProviderContext]:
        authorize_source(context, scope, workspace_id)
        # Scope objects, IDs and tenant membership are never sufficient alone.
        await authorize_workspace(context, workspace_id, "manage_settings")
        try:
            await privacy.require_consent(context, workspace_id, "financial_data")
        except FinancialAccessDenied:
            raise ProviderError(ErrorCode.DENIED) from None
        row = (
            (
                await context.session.execute(
                    text(
                        "SELECT id AS namespace_id,tenant_id,provider,environment,configuration_ref "
                        "FROM app.provider_namespaces WHERE tenant_id=:tenant AND id=:id AND status='active'"
                    ),
                    {"tenant": context.scope.tenant_id, "id": namespace_id},
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise ProviderError(ErrorCode.DENIED)
        try:
            value = NamespaceMapping.model_validate({"connection_id": namespace_id, **dict(row)})
        except ValueError:
            raise ProviderError(ErrorCode.DENIED) from None
        identity = NamespaceIdentity(
            value.tenant_id,
            value.namespace_id,
            value.provider,
            value.environment,
            value.configuration_ref,
        )
        return self.registry.resolve(identity), ProviderContext(identity, context.scope.user_id)

    async def _binding(
        self,
        context: VerifiedTenantTransaction,
        scope: WorkspaceScope,
        connection_id: UUID,
    ) -> _Binding:
        context.require_scope(scope.tenant)
        row = (
            (
                await context.session.execute(
                    text(
                        "SELECT workspace_id,provider_namespace_id,external_id FROM app.connections "
                        "WHERE tenant_id=:tenant AND id=:id AND namespace=:actor "
                        "AND workspace_id=ANY(CAST(:ids AS uuid[]))"
                    ),
                    {
                        "tenant": context.scope.tenant_id,
                        "id": connection_id,
                        "actor": context.scope.user_id,
                        "ids": list(scope.workspace_ids),
                    },
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise ProviderError(ErrorCode.DENIED)
        adapter, provider_context = await self._namespace(
            context, scope, row["workspace_id"], row["provider_namespace_id"]
        )
        try:
            await context.session.execute(
                text("SELECT app.lifecycle_require_acquisition(:id)"), {"id": connection_id}
            )
        except Exception as error:
            from sqlalchemy.exc import DBAPIError

            if isinstance(error, DBAPIError) and getattr(error.orig, "sqlstate", None) == "42501":
                raise ProviderError(ErrorCode.DISCONNECTED) from None
            raise
        return _Binding(adapter, provider_context, row["workspace_id"], row["external_id"])

    async def capabilities(
        self,
        context: VerifiedTenantTransaction,
        scope: WorkspaceScope,
        workspace_id: UUID,
        namespace_id: UUID,
    ) -> Capabilities:
        adapter, _ = await self._namespace(context, scope, workspace_id, namespace_id)
        return await adapter.get_capabilities()

    async def connect(
        self,
        context: VerifiedTenantTransaction,
        scope: WorkspaceScope,
        workspace_id: UUID,
        namespace_id: UUID,
        reference: str,
    ) -> CanonicalConnection:
        adapter, provider_context = await self._namespace(
            context, scope, workspace_id, namespace_id
        )
        await adapter.create_profile(provider_context)
        # Tenant/source/namespace availability is checked between lifecycle steps.
        await self._namespace(context, scope, workspace_id, namespace_id)
        session = await adapter.create_connection_session(provider_context, reference)
        if session.connection.status != "connected":
            raise ProviderError(ErrorCode.DISCONNECTED)
        await self._namespace(context, scope, workspace_id, namespace_id)
        return await finance.create_connection(
            context, scope, workspace_id, session.connection.external_id, namespace_id=namespace_id
        )

    async def discover(
        self,
        context: VerifiedTenantTransaction,
        scope: WorkspaceScope,
        workspace_id: UUID,
        namespace_id: UUID,
        page: PageRequest = PageRequest(),
    ) -> Page[Connection]:
        adapter, provider_context = await self._namespace(
            context, scope, workspace_id, namespace_id
        )
        result = await adapter.get_connections(provider_context, page)
        await self._namespace(context, scope, workspace_id, namespace_id)
        # A profile may span workspaces. Its discovery is never authority to
        # disclose handles outside the independently selected source projection.
        visible = set(
            (
                await context.session.execute(
                    text(
                        "SELECT external_id FROM app.connections WHERE tenant_id=:tenant "
                        "AND provider_namespace_id=:namespace AND namespace=:actor "
                        "AND workspace_id=ANY(CAST(:ids AS uuid[]))"
                    ),
                    {
                        "tenant": context.scope.tenant_id,
                        "namespace": namespace_id,
                        "actor": context.scope.user_id,
                        "ids": list(scope.workspace_ids),
                    },
                )
            )
            .scalars()
            .all()
        )
        return Page(
            tuple(item for item in result.items if item.external_id in visible), result.next_page
        )

    async def sync_page(
        self,
        context: VerifiedTenantTransaction,
        scope: WorkspaceScope,
        connection_id: UUID,
        page: PageRequest = PageRequest(),
        checkpoint: str | None = None,
    ) -> SyncBatch:
        binding = await self._binding(context, scope, connection_id)
        batch = await binding.adapter.sync_transactions(
            binding.provider_context, SyncRequest(binding.external_id, page, checkpoint)
        )
        await self._binding(context, scope, connection_id)
        return batch

    async def refresh(
        self,
        context: VerifiedTenantTransaction,
        scope: WorkspaceScope,
        connection_id: UUID,
    ) -> None:
        binding = await self._binding(context, scope, connection_id)
        await binding.adapter.refresh_connection(binding.provider_context, binding.external_id)

    async def disconnect(
        self,
        context: VerifiedTenantTransaction,
        scope: WorkspaceScope,
        connection_id: UUID,
    ) -> Connection:
        binding = await self._binding(context, scope, connection_id)
        return await binding.adapter.disconnect(binding.provider_context, binding.external_id)

    async def enrich_page(
        self,
        context: VerifiedTenantTransaction,
        scope: WorkspaceScope,
        connection_id: UUID,
        page: PageRequest = PageRequest(),
    ) -> tuple[EnrichmentResult, ...]:
        transactions = (await self.sync_page(context, scope, connection_id, page)).transactions
        binding = await self._binding(context, scope, connection_id)
        if len(transactions) > 100:
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        # Fetch through the authorized connection; never accept arbitrary financial
        # payloads from a caller as permission to enrich them.
        existing = tuple(
            EnrichmentResult(t.account_id, t.external_id, t.enrichment)
            for t in transactions
            if t.enrichment is not None
        )
        pending = tuple(t for t in transactions if t.enrichment is None)
        if not pending:
            return existing
        adapter = self.registry.enrichment(binding.provider_context.namespace)
        results = await adapter.enrich_transactions(
            binding.provider_context, binding.external_id, pending
        )
        await self._binding(context, scope, connection_id)
        if {(t.account_id, t.transaction_id) for t in results} != {
            (t.account_id, t.external_id) for t in pending
        } or len(results) != len(pending):
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        return existing + results

    async def import_snapshot(
        self,
        context: VerifiedTenantTransaction,
        scope: WorkspaceScope,
        connection_id: UUID,
    ) -> ImportResult:
        """Bounded mock import, atomic via savepoint; not a production sync engine.

        No enrichment calls or inferred removals; classifications are untouched.
        Fixed writers recheck namespace/tenant/source and revisions at persistence.
        """
        binding = await self._binding(context, scope, connection_id)
        adapter, pc = binding.adapter, binding.provider_context
        accounts = await adapter.get_accounts(pc, binding.external_id)
        await self._binding(context, scope, connection_id)
        balances = await adapter.get_balances(pc, binding.external_id)
        if not 1 <= len(accounts) <= 100 or len(balances) > 100:
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        account_keys = {item.external_id for item in accounts}
        if len(account_keys) != len(accounts) or any(
            b.account_id not in account_keys for b in balances
        ):
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        transactions: list[ProviderTransaction] = []
        token = None
        seen: set[str] = set()
        snapshot = None
        for _ in range(10):
            batch = await self.sync_page(context, scope, connection_id, PageRequest(100, token))
            if batch.mode != "bounded_snapshot" or batch.next_checkpoint is not None:
                raise ProviderError(ErrorCode.UNSUPPORTED)
            metadata = (
                batch.snapshot_ref,
                batch.history_start,
                batch.history_end,
                batch.observed_at,
            )
            if snapshot is not None and snapshot != metadata:
                raise ProviderError(ErrorCode.INVALID_RESPONSE)
            snapshot = metadata
            if len(batch.transactions) > 100:
                raise ProviderError(ErrorCode.INVALID_RESPONSE)
            transactions.extend(batch.transactions)
            token = batch.next_page
            if token is None:
                break
            if token in seen:
                raise ProviderError(ErrorCode.INVALID_RESPONSE)
            seen.add(token)
        else:
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        identities = {(item.account_id, item.external_id) for item in transactions}
        if len(identities) != len(transactions) or any(
            item.account_id not in account_keys for item in transactions
        ):
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        await self._binding(context, scope, connection_id)
        canonical_accounts: dict[str, UUID] = {}
        canonical_transactions = []
        # Partial adapter batches cannot leave partial canonical state if a caller
        # catches an error inside its wider verified transaction.
        async with context.session.begin_nested():
            for item in accounts:
                account = await finance.create_account(
                    context, scope, binding.workspace_id, connection_id, item
                )
                canonical_accounts[item.external_id] = account.id
            for balance in balances:
                await finance.record_balance(
                    context,
                    scope,
                    canonical_accounts[balance.account_id],
                    balance.snapshot_ref,
                    balance.value,
                )
            for transaction_item in transactions:
                account_id = canonical_accounts[transaction_item.account_id]
                revision = (
                    await context.session.execute(
                        text(
                            "SELECT source_revision FROM app.transactions WHERE tenant_id=:tenant "
                            "AND account_id=:account AND external_id=:external"
                        ),
                        {
                            "tenant": context.scope.tenant_id,
                            "account": account_id,
                            "external": transaction_item.external_id,
                        },
                    )
                ).scalar_one_or_none()
                result = await finance.import_transaction(
                    context,
                    scope,
                    account_id,
                    transaction_item.external_id,
                    transaction_item.facts,
                    revision if revision is not None else 0,
                )
                canonical_transactions.append(result.id)
        assert snapshot is not None
        return ImportResult(
            connection_id,
            tuple(canonical_accounts.values()),
            tuple(canonical_transactions),
            snapshot[0],
        )
