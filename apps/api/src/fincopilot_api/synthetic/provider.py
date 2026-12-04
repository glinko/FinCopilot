"""Generated source serving through accepted P0-08 context/page contracts."""
from typing import Literal

from fincopilot_financial_domain.models import AccountInput

from fincopilot_api.providers.contracts import (
    Capabilities,
    ConnectionSession,
    EnrichmentResult,
    ErrorCode,
    ProviderBalance,
    ProviderContext,
    ProviderError,
    ProviderTransaction,
    Support,
    SyncBatch,
    SyncRequest,
)
from fincopilot_api.providers.mock import MockProvider
from fincopilot_api.synthetic.contracts import ConnectionSpec, Dataset


class DatasetProvider(MockProvider):
    def __init__(self, dataset: Dataset, scenario: Literal["normal", "delayed", "error"] = "normal"):
        super().__init__()
        if scenario not in {"normal", "delayed", "error"}:
            raise ProviderError(ErrorCode.INVALID_REQUEST)
        self.dataset = dataset
        self.mode = scenario
        self._references: dict[str, ConnectionSpec] = {}

    async def get_capabilities(self) -> Capabilities:
        yes, no = Support.SUPPORTED, Support.UNSUPPORTED
        return Capabilities(yes, yes, yes, yes, yes, yes, no, yes, yes, no,
            "bounded_snapshot", (self.dataset.history_end - self.dataset.history_start).days + 1)

    async def create_connection_session(self, context: ProviderContext, reference: str) -> ConnectionSession:
        spec = next((c for c in self.dataset.connections if c.key == reference), None)
        if spec is None:
            raise ProviderError(ErrorCode.INVALID_REQUEST)
        session = await super().create_connection_session(context, reference)
        self._references[session.connection.external_id] = spec
        return session

    def _spec(self, context: ProviderContext, connection_id: str) -> ConnectionSpec:
        self._connection(context, connection_id)
        if self.mode in {"delayed", "error"}:
            raise ProviderError(ErrorCode.UNAVAILABLE)
        spec = self._references.get(connection_id)
        if spec is None:
            raise ProviderError(ErrorCode.DENIED)
        return spec

    async def get_accounts(self, context: ProviderContext, connection_id: str) -> tuple[AccountInput, ...]:
        return self._spec(context, connection_id).accounts

    async def get_balances(self, context: ProviderContext, connection_id: str) -> tuple[ProviderBalance, ...]:
        return self._spec(context, connection_id).balances

    async def sync_transactions(self, context: ProviderContext, request: SyncRequest) -> SyncBatch:
        spec = self._spec(context, request.connection_id)
        if request.checkpoint is not None:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        key = request.connection_id + ":" + self.dataset.dataset_id.hex
        offset = self._offset(context, key, request.page, len(spec.transactions))
        end = offset + request.page.limit
        token = self._id(context, "page", f"{key}:{end}") if end < len(spec.transactions) else None
        return SyncBatch("bounded_snapshot", spec.transactions[offset:end],
            "synthetic-" + self.dataset.dataset_id.hex, token, None,
            self.dataset.history_start, self.dataset.history_end, self.dataset.observed_at)

    async def enrich_transactions(self, context: ProviderContext, connection_id: str,
                                  transactions: tuple[ProviderTransaction, ...]) -> tuple[EnrichmentResult, ...]:
        self._spec(context, connection_id)
        raise ProviderError(ErrorCode.UNSUPPORTED)

    async def get_available_categories(self, context: ProviderContext) -> tuple[str, ...]:
        self._profile(context)
        raise ProviderError(ErrorCode.UNSUPPORTED)
