"""Bounded balance observations; source authority never comes from a reader."""

import hashlib
import json
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal, Protocol
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.money import Money
from pydantic import Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api.identity import Principal
from fincopilot_api.initial_sync import InventoryRef
from fincopilot_api.provider_usage import OwnerMeter, metered
from fincopilot_api.providers.contracts import ErrorCode, ProviderBalance, ProviderError
from fincopilot_api.providers.quiltt import Account, DataModel
from fincopilot_api.tenancy import VerifiedTenantTransaction, verified_tenant_transaction


class BalanceAccount(DataModel):
    id: UUID
    external_id: str
    currency: str | None
    exponent: int | None
    account_type: Literal["checking", "savings", "credit_card", "loan", "other"]


class BalanceScope(DataModel):
    tenant: UUID
    binding: UUID
    adapter: Literal["mock", "quiltt"]
    environment: Literal["synthetic", "sandbox"]
    configuration_ref: str
    connectivity_origin: Literal["mock", "plaid", "mx", "finicity"] = "mock"
    profile_id: str
    proof: dict[str, object] = Field(repr=False)
    inventory: tuple[InventoryRef, ...] = Field(min_length=1, max_length=100)
    accounts: tuple[BalanceAccount, ...] = Field(min_length=1, max_length=100)


class BalanceReader(Protocol):
    async def fetch(self, scope: BalanceScope) -> tuple[Account | ProviderBalance, ...]: ...


BalanceReaderFactory = Callable[[BalanceScope], AbstractAsyncContextManager[BalanceReader]]


async def prepare(context: VerifiedTenantTransaction, binding: UUID) -> BalanceScope:
    context.require_scope(context.scope)
    data = await context.session.scalar(
        text("SELECT app.balance_prepare(:binding)"), {"binding": binding}
    )
    return BalanceScope.model_validate(data)


def normalize(
    scope: BalanceScope, rows: tuple[Account | ProviderBalance, ...]
) -> list[dict[str, object]]:
    """Exact source values + debt-positive canonical values, no synthetic bank time."""
    if type(rows) is not tuple or len(rows) > 100:
        raise FinancialValidation("Invalid balance batch")
    mapped = {a.external_id: a for a in scope.accounts}
    inventory = {a.account for a in scope.inventory}
    seen: set[str] = set()
    result: list[dict[str, object]] = []
    for row in rows:
        external = (
            row.id
            if isinstance(row, Account)
            else row.account_id
            if isinstance(row, ProviderBalance)
            else None
        )
        if external is None or external in seen or external not in inventory:
            raise FinancialValidation("Balance inventory mismatch")
        seen.add(external)
        if external not in mapped:
            continue
        account = mapped[external]
        if account.currency is None or account.exponent is None:
            raise FinancialValidation("Balance account semantics unavailable")
        unit = Money(0, account.currency, account.exponent)
        debt = account.account_type in {"credit_card", "loan"}
        identity = source = None
        if scope.adapter == "quiltt" and isinstance(row, Account):
            if row.currency_code != account.currency or (
                account.account_type != "other"
                and row.kind
                != (
                    "CREDIT"
                    if account.account_type == "credit_card"
                    else "LOAN"
                    if debt
                    else "DEPOSITORY"
                )
            ):
                raise FinancialValidation("Balance account semantics mismatch")
            balance = row.balance

            def minor(value: Decimal | None) -> int | None:
                return (
                    None
                    if value is None
                    else Money.from_major(value, unit.currency, unit.currency_exponent).amount_minor
                )

            raw = {
                key: minor(getattr(balance, key)) if balance else None
                for key in ("current", "available", "limit")
            }
            observed = balance.at if balance else None
            identity = balance.id if balance else None
            source = balance.source if balance else None
            current, available, limit = raw["current"], raw["available"], raw["limit"]
            current = -current if debt and current is not None else current
            revolving = account.account_type == "credit_card"
            credit = available if revolving else None
            # Capacity is nonnegative, unlike signed outstanding debt. Quiltt's
            # guide shows a negative limit; its schema also permits positive.
            credit_limit = abs(limit) if revolving and limit is not None else None
            available = None if debt else available
            if account.account_type == "other":
                # Preserve original facts without inventing asset/debt semantics.
                current = available = credit = credit_limit = None
        elif scope.adapter == "mock" and isinstance(row, ProviderBalance):
            value = row.value
            for money_amount in (
                value.current,
                value.available,
                value.credit_limit,
                value.available_credit,
            ):
                if money_amount is not None:
                    unit.compatible(money_amount)
            if (debt and value.available is not None) or (
                not debt and (value.credit_limit is not None or value.available_credit is not None)
            ):
                raise FinancialValidation("Balance cash/credit mismatch")
            current, available, credit_limit, credit = (
                a.amount_minor if a is not None else None
                for a in (
                    value.current,
                    value.available,
                    value.credit_limit,
                    value.available_credit,
                )
            )
            raw = {
                "current": current,
                "available": available,
                "limit": credit_limit,
                "available_credit": credit,
            }
            observed, identity, source = value.observed_at, row.snapshot_ref, "synthetic"
        else:
            raise FinancialValidation("Balance adapter mismatch")
        for amount in (current, available, credit_limit, credit):
            if amount is not None:
                Money(amount, unit.currency, unit.currency_exponent)
        data: dict[str, object] = {
            "account": external,
            "currency": unit.currency,
            "currency_exponent": unit.currency_exponent,
            "current_minor": str(current) if current is not None else None,
            "available_minor": str(available) if available is not None else None,
            "credit_limit_minor": str(credit_limit) if credit_limit is not None else None,
            "available_credit_minor": str(credit) if credit is not None else None,
            "observed_at": observed.astimezone(timezone.utc).isoformat()
            if observed is not None
            else None,
            "provider_balance_id": identity,
            "provider_source": source,
            "raw_values": {
                key: str(amount) if amount is not None else None for key, amount in raw.items()
            },
        }
        fingerprint = json.dumps(
            identity if identity else data, sort_keys=True, separators=(",", ":")
        )
        data["snapshot_ref"] = (
            "balance-v1:"
            + hashlib.sha256(
                json.dumps([str(scope.binding), external, fingerprint]).encode()
            ).hexdigest()
        )
        result.append(data)
    # A missing account is incomplete coverage, never a zero balance or deletion.
    return result


async def commit(
    context: VerifiedTenantTransaction,
    scope: BalanceScope,
    rows: tuple[Account | ProviderBalance, ...],
    retrieved_at: datetime,
) -> tuple[UUID, ...]:
    context.require_scope(context.scope)
    if (
        scope.tenant != context.scope.tenant_id
        or retrieved_at.tzinfo is None
        or retrieved_at.utcoffset() is None
    ):
        raise FinancialValidation("Balance scope/time mismatch")
    data = normalize(scope, rows)
    value = await context.session.scalar(
        text(
            "SELECT app.balance_commit(:binding,CAST(:proof AS jsonb),CAST(:rows AS jsonb),:retrieved)"
        ),
        {
            "binding": scope.binding,
            "proof": json.dumps(scope.proof),
            "rows": json.dumps(data),
            "retrieved": retrieved_at,
        },
    )
    return tuple(UUID(item) for item in value)


async def synchronize(
    factory: async_sessionmaker[AsyncSession],
    principal: Principal,
    tenant: UUID,
    binding: UUID,
    readers: BalanceReaderFactory,
) -> tuple[UUID, ...]:
    # No DB locks held across HTTP. Commit obtains fresh locks and compares the
    # complete proof, so consent revocation/configuration changes cannot resurrect data.
    async with verified_tenant_transaction(factory, principal, tenant) as context:
        scope = await prepare(context, binding)

        async def current(proof_context: VerifiedTenantTransaction) -> None:
            if (await prepare(proof_context, binding)).proof != scope.proof:
                raise ProviderError(ErrorCode.DENIED)

        meter = await OwnerMeter.for_binding(context, factory, principal, binding, current)
    with metered(meter):
        async with readers(scope) as reader:
            rows = await reader.fetch(scope)
    async with verified_tenant_transaction(factory, principal, tenant) as context:
        return await commit(context, scope, rows, datetime.now(timezone.utc))


async def choose_source(
    context: VerifiedTenantTransaction,
    account: UUID,
    binding: UUID,
    expected_revision: int,
    request_id: UUID,
) -> UUID:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.balance_choose_source(:account,:binding,:revision,:key)"),
        {"account": account, "binding": binding, "revision": expected_revision, "key": request_id},
    )
    return UUID(str(value))
