"""Version-bound enrichment observations; bank facts and confirmed decisions stay separate."""

import json
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import datetime, timezone
from typing import Literal, Protocol
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialConflict, FinancialValidation
from fincopilot_financial_domain.money import Money
from pydantic import AwareDatetime, Field, StrictBool, StrictStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api.identity import Principal
from fincopilot_api.initial_sync import InventoryRef
from fincopilot_api.provider_usage import OwnerMeter, UsageUnavailable, metered
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.quiltt import DataModel, Transaction
from fincopilot_api.tenancy import VerifiedTenantTransaction, verified_tenant_transaction


class BankIdentity(DataModel):
    amount_minor: str
    currency: str
    currency_exponent: int
    transaction_date: str
    status: Literal["pending", "posted", "removed"]


class EnrichmentScope(DataModel):
    tenant: UUID
    binding: UUID
    adapter: Literal["mock", "quiltt"]
    environment: Literal["synthetic", "sandbox"]
    configuration_ref: str
    connectivity_origin: Literal["mock", "plaid", "mx", "finicity"] = "mock"
    profile_id: str
    external_id: str
    external_account_id: str
    transaction: UUID
    canonical: UUID
    source_revision: int
    canonical_revision: int
    route_revision: int
    facts: BankIdentity
    inventory: tuple[InventoryRef, ...] = Field(min_length=1, max_length=100)
    proof: dict[str, object] = Field(repr=False)


class EnrichmentResult(DataModel):
    status: Literal["pending", "partial", "complete", "not_applicable", "unsupported", "failed"]
    category: StrictStr | None = Field(default=None, max_length=255)
    recurring: StrictBool | None = None
    tags: tuple[StrictStr, ...] | None = Field(default=None, max_length=100)
    observed_at: AwareDatetime | None = None
    reason: (
        Literal[
            "missing", "schema_unsupported", "provider_unavailable", "provider_invalid", "removed"
        ]
        | None
    ) = None


def validate_result(result: EnrichmentResult) -> EnrichmentResult:
    values = [result.category, *(result.tags or ())]
    if any(
        v is not None
        and (not v.strip() or len(v) > 255 or any(ord(c) < 32 or ord(c) == 127 for c in v))
        for v in values
    ):
        raise FinancialValidation("Invalid enrichment text")
    present = [result.category is not None, result.recurring is not None, result.tags is not None]
    if result.status in {"complete", "partial"}:
        if result.observed_at is None or (result.status == "complete") != all(present):
            raise FinancialValidation("Invalid enrichment coverage")
    elif any(present) or (result.observed_at is not None and result.status != "pending"):
        raise FinancialValidation("Unexpected enrichment values")
    return result


def observed(scope: EnrichmentScope, row: Transaction | None) -> EnrichmentResult:
    if row is None:
        return EnrichmentResult(status="pending", reason="missing")
    bank = scope.facts
    amount = Money.from_major(row.amount, bank.currency, bank.currency_exponent)
    if (
        row.id != scope.external_id
        or row.account.id != scope.external_account_id
        or row.currency_code != bank.currency
        or str(amount.amount_minor) != bank.amount_minor
        or row.date.isoformat() != bank.transaction_date
        or row.status.lower() != bank.status
    ):
        raise FinancialConflict("Enrichment bank version differs")
    item = row.remote_data.fingoal if row.remote_data is not None else None
    enrichment = item.enrichment if item is not None else None
    response = enrichment.response if enrichment is not None else None
    if enrichment is None:
        return EnrichmentResult(status="pending", reason="missing")
    if response is None:
        return EnrichmentResult(
            status="pending", reason="missing", observed_at=enrichment.timestamp
        )
    complete = all(
        value is not None for value in (response.category, response.recurring, response.tags)
    )
    return validate_result(
        EnrichmentResult(
            status="complete" if complete else "partial",
            category=response.category,
            recurring=response.recurring,
            tags=response.tags,
            observed_at=enrichment.timestamp,
        )
    )


class EnrichmentReader(Protocol):
    async def fetch(self, scope: EnrichmentScope) -> Transaction | EnrichmentResult | None: ...


ReaderFactory = Callable[[EnrichmentScope], AbstractAsyncContextManager[EnrichmentReader]]


async def configure(
    context: VerifiedTenantTransaction,
    binding: UUID,
    account: UUID,
    expected_revision: int,
    enabled: bool,
    request_id: UUID,
) -> UUID:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.enrichment_configure(:binding,:account,:revision,:enabled,:key)"),
        {
            "binding": binding,
            "account": account,
            "revision": expected_revision,
            "enabled": enabled,
            "key": request_id,
        },
    )
    return UUID(str(value))


async def prepare(
    context: VerifiedTenantTransaction, binding: UUID, transaction: UUID
) -> EnrichmentScope:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.enrichment_prepare(:binding,:transaction)"),
        {"binding": binding, "transaction": transaction},
    )
    return EnrichmentScope.model_validate(value)


async def commit(
    context: VerifiedTenantTransaction,
    scope: EnrichmentScope,
    result: EnrichmentResult,
    retrieved_at: datetime,
) -> UUID:
    context.require_scope(context.scope)
    validate_result(result)
    if (
        scope.tenant != context.scope.tenant_id
        or retrieved_at.tzinfo is None
        or retrieved_at.utcoffset() is None
    ):
        raise FinancialValidation("Enrichment scope/time unavailable")
    value = await context.session.scalar(
        text(
            "SELECT app.enrichment_commit(:binding,:target,CAST(:proof AS jsonb),CAST(:result AS jsonb),:retrieved)"
        ),
        {
            "binding": scope.binding,
            "target": scope.canonical,
            "proof": json.dumps(scope.proof),
            "result": result.model_dump_json(),
            "retrieved": retrieved_at,
        },
    )
    return UUID(str(value))


async def history(
    context: VerifiedTenantTransaction, transaction: UUID, limit: int = 50, offset: int = 0
) -> list[dict[str, object]]:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.enrichment_history(:target,:limit,:offset)"),
        {"target": transaction, "limit": limit, "offset": offset},
    )
    if not isinstance(value, list):
        raise FinancialValidation("Invalid enrichment history")
    return value


async def synchronize(
    factory: async_sessionmaker[AsyncSession],
    principal: Principal,
    tenant: UUID,
    binding: UUID,
    transaction: UUID,
    readers: ReaderFactory,
) -> UUID:
    async with verified_tenant_transaction(factory, principal, tenant) as context:
        scope = await prepare(context, binding, transaction)

        async def current(proof_context: VerifiedTenantTransaction) -> None:
            if (await prepare(proof_context, binding, transaction)).proof != scope.proof:
                raise ProviderError(ErrorCode.DENIED)

        meter = await OwnerMeter.for_binding(context, factory, principal, binding, current)
    if scope.facts.status == "removed":
        result = EnrichmentResult(status="not_applicable", reason="removed")
    else:
        try:
            with metered(meter):
                async with readers(scope) as reader:
                    item = await reader.fetch(scope)
            result = item if isinstance(item, EnrichmentResult) else observed(scope, item)
            validate_result(result)
        except UsageUnavailable:
            # Local accounting denied dispatch; do not invent a failed provider
            # observation or overwrite the previous authorized enrichment result.
            raise
        except ProviderError as error:
            result = EnrichmentResult(
                status="failed",
                reason="provider_unavailable"
                if error.code == ErrorCode.UNAVAILABLE
                else "provider_invalid",
            )
        except FinancialValidation:
            result = EnrichmentResult(status="failed", reason="provider_invalid")
    async with verified_tenant_transaction(factory, principal, tenant) as context:
        return await commit(context, scope, result, datetime.now(timezone.utc))


def profile_insights() -> None:
    """No verified necessary Profile field/rights contract; never fetch this data."""
    raise ProviderError(ErrorCode.UNSUPPORTED)
