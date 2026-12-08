"""Scoped usage reservations; estimates, HTTP attempts and invoices are distinct."""

import asyncio
import json
import re
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Literal, Protocol
from uuid import UUID, uuid4

import httpx2 as httpx
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api.identity import Principal
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.telemetry.events import CURRENT
from fincopilot_api.tenancy import VerifiedTenantTransaction, verified_tenant_transaction

if TYPE_CHECKING:
    from fincopilot_api.telemetry.metrics import Telemetry
    from fincopilot_api.worker.contracts import WorkerConfig

OPERATIONS = frozenset(
    {
        "schema",
        "inventory",
        "bank_page",
        "balance",
        "enrichment_read",
        "profile_read",
        "profile_create",
        "session_issue",
        "session_check",
        "environment_check",
        "privacy_revoke",
        "privacy_delete",
        "synthetic_read",
    }
)
PRIVACY_OPERATIONS = frozenset({"privacy_revoke", "privacy_delete"})
OUTCOMES = frozenset({"success", "transient", "denied", "invalid", "unknown"})
ATOM_SCALE = 6


class UsageUnavailable(ProviderError):
    def __init__(self, *, limited: bool = False):
        super().__init__(ErrorCode.UNAVAILABLE)
        self.limited = limited
        self.retry_after_seconds: int | None = None


class AttemptMeter(Protocol):
    async def reserve(self, operation: str, key: UUID) -> UUID: ...
    async def finish(self, identity: UUID, outcome: str, duration_ms: int) -> None: ...


METER: ContextVar[AttemptMeter | None] = ContextVar("provider_attempt_meter", default=None)


@contextmanager
def metered(meter: AttemptMeter) -> Iterator[None]:
    token = METER.set(meter)
    try:
        yield
    finally:
        METER.reset(token)


def outcome_for(error: BaseException) -> str:
    code = getattr(error, "code", None)
    if code in {ErrorCode.DENIED, ErrorCode.DISCONNECTED}:
        return "denied"
    if code in {ErrorCode.INVALID_REQUEST, ErrorCode.INVALID_RESPONSE}:
        return "invalid"
    if isinstance(error, (TimeoutError, OSError, httpx.HTTPError)) or code == ErrorCode.UNAVAILABLE:
        return "transient"
    return "unknown"


@asynccontextmanager
async def attempt(
    operation: str, *, provider: Literal["quiltt", "mock"] = "quiltt"
) -> AsyncIterator[None]:
    """One wrapper per actual local transport invocation, including retries.

    A durable reservation is committed before network work. Process loss can leave
    it unknown: never pretend it proves upstream receipt or refund its quota.
    Technical metric failure cannot change a returned provider result. A selected
    durable meter failure BEFORE dispatch fails closed; finish failure leaves the
    already charged reservation unknown without replaying the request.
    """
    if operation not in OPERATIONS or provider not in {"quiltt", "mock"}:
        raise ValueError("Unsupported provider measurement")
    meter = METER.get()
    try:
        identity = await meter.reserve(operation, uuid4()) if meter else None
    except Exception as error:
        if isinstance(error, UsageUnavailable) and error.limited:
            current = CURRENT.get()
            if current:
                current.telemetry.budget_denied(operation)
        if operation not in PRIVACY_OPERATIONS:
            raise
        # Required cleanup must not depend on availability of financial accounting.
        # The separately authorized privacy job retains its own progress evidence.
        meter, identity = None, None
    started, outcome = time.perf_counter(), "unknown"
    try:
        yield
        outcome = "success"
    except BaseException as error:
        outcome = outcome_for(error)
        raise
    finally:
        seconds = time.perf_counter() - started
        if meter and identity:
            try:
                await meter.finish(identity, outcome, min(2147483647, int(seconds * 1000)))
            except (Exception, asyncio.CancelledError):
                # The durable pre-call receipt remains charged/unknown. Do not
                # recreate erased rows, retry a mutation or conceal provider errors.
                pass
        span = CURRENT.get()
        if span:
            span.telemetry.provider(
                operation, outcome, seconds, scoped=meter is not None, provider=provider
            )


@dataclass(frozen=True)
class Rate:
    operation: str
    unit_atoms: int

    def __post_init__(self) -> None:
        if self.operation not in OPERATIONS or type(self.unit_atoms) is not int:
            raise ValueError("Invalid attempt rate")
        if not 0 <= self.unit_atoms <= 10**12:
            raise ValueError("Invalid attempt rate")


@dataclass(frozen=True)
class Policy:
    start: datetime
    end: datetime
    max_attempts: int | None = None
    max_estimated_atoms: int | None = None
    currency: Literal["USD", "EUR"] | None = None
    rate_card_version: str | None = None
    provenance: str | None = None
    rates: tuple[Rate, ...] = ()

    def __post_init__(self) -> None:
        if self.start.utcoffset() is None or self.end.utcoffset() is None:
            raise ValueError("Aware policy bounds required")
        if not 0 < (self.end - self.start).total_seconds() <= 366 * 86400:
            raise ValueError("Invalid policy window")
        if self.max_attempts is not None and (
            type(self.max_attempts) is not int or not 1 <= self.max_attempts <= 10**9
        ):
            raise ValueError("Invalid attempt cap")
        if self.max_estimated_atoms is not None and (
            type(self.max_estimated_atoms) is not int or not 1 <= self.max_estimated_atoms <= 10**24
        ):
            raise ValueError("Invalid estimate cap")
        if len(self.rates) > len(OPERATIONS) or len({r.operation for r in self.rates}) != len(
            self.rates
        ):
            raise ValueError("Duplicate rates")
        if self.rates:
            if self.currency not in {"USD", "EUR"} or any(
                not isinstance(v, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", v)
                for v in (self.rate_card_version, self.provenance)
            ):
                raise ValueError("Versioned quote evidence required")
        elif any(v is not None for v in (self.currency, self.rate_card_version, self.provenance)):
            raise ValueError("No price is known without explicit rates")
        if self.max_estimated_atoms is not None and not self.rates:
            raise ValueError("Priced cap requires explicit rates")


def estimate(attempts: int, rate: Rate | None) -> Decimal | None:
    if type(attempts) is not int or not 0 <= attempts <= 10**9:
        raise ValueError("Invalid attempt count")
    if rate is None:
        return None
    # Decimal tuple construction is exact even if a caller changed its context.
    digits = tuple(int(value) for value in str(attempts * rate.unit_atoms))
    return Decimal((0, digits, -ATOM_SCALE))


async def configure(
    context: VerifiedTenantTransaction,
    workspace: UUID,
    configuration: UUID,
    policy: Policy,
    expected_revision: int,
) -> int:
    context.require_scope(context.scope)
    result = await context.session.scalar(
        text(
            "SELECT app.provider_usage_configure(:workspace,:configuration,:expected,CAST(:policy AS jsonb))"
        ),
        {
            "workspace": workspace,
            "configuration": configuration,
            "expected": expected_revision,
            "policy": json.dumps(
                {
                    "start": policy.start.isoformat(),
                    "end": policy.end.isoformat(),
                    "max_attempts": policy.max_attempts,
                    "max_estimated_atoms": str(policy.max_estimated_atoms)
                    if policy.max_estimated_atoms is not None
                    else None,
                    "currency": policy.currency,
                    "rate_card_version": policy.rate_card_version,
                    "provenance": policy.provenance,
                    "rates": [
                        {"operation": r.operation, "unit_atoms": str(r.unit_atoms)}
                        for r in policy.rates
                    ],
                }
            ),
        },
    )
    if type(result) is not int:
        raise UsageUnavailable()
    return result


async def summary(
    context: VerifiedTenantTransaction, workspace: UUID, configuration: UUID
) -> dict[str, Any]:
    context.require_scope(context.scope)
    result = await context.session.scalar(
        text("SELECT app.provider_usage_summary(:workspace,:configuration)"),
        {"workspace": workspace, "configuration": configuration},
    )
    if not isinstance(result, dict):
        raise UsageUnavailable()
    return result


class OwnerMeter:
    def __init__(
        self,
        factory: async_sessionmaker[AsyncSession],
        principal: Principal,
        tenant: UUID,
        workspace: UUID,
        configuration: UUID,
        authorize: Callable[[VerifiedTenantTransaction], Awaitable[None]] | None = None,
    ):
        self.authorize = authorize
        self.factory, self.principal = factory, principal
        self.tenant, self.workspace, self.configuration = tenant, workspace, configuration

    @classmethod
    async def for_binding(
        cls,
        context: VerifiedTenantTransaction,
        factory: async_sessionmaker[AsyncSession],
        principal: Principal,
        binding: UUID,
        authorize: Callable[[VerifiedTenantTransaction], Awaitable[None]],
    ) -> "OwnerMeter":
        context.require_scope(context.scope)
        row = (
            await context.session.execute(
                text(
                    "SELECT workspace_id,configuration_id FROM app.provider_source_bindings WHERE tenant_id=:tenant AND id=:id"
                ),
                {"tenant": context.scope.tenant_id, "id": binding},
            )
        ).one_or_none()
        if row is None:
            raise ProviderError(ErrorCode.DENIED)
        return cls(
            factory,
            principal,
            context.scope.tenant_id,
            row.workspace_id,
            row.configuration_id,
            authorize,
        )

    async def reserve(self, operation: str, key: UUID) -> UUID:
        try:
            async with verified_tenant_transaction(
                self.factory, self.principal, self.tenant
            ) as context:
                if self.authorize:
                    await self.authorize(context)
                result = await context.session.scalar(
                    text(
                        "SELECT app.provider_usage_reserve(:workspace,:configuration,:operation,:key)"
                    ),
                    {
                        "workspace": self.workspace,
                        "configuration": self.configuration,
                        "operation": operation,
                        "key": key,
                    },
                )
            if not isinstance(result, UUID):
                raise UsageUnavailable(limited=True)
            return result
        except DBAPIError as error:
            if getattr(error.orig, "sqlstate", None) == "42501":
                raise ProviderError(ErrorCode.DENIED) from None
            raise UsageUnavailable() from None

    async def finish(self, identity: UUID, outcome: str, duration_ms: int) -> None:
        async with verified_tenant_transaction(
            self.factory, self.principal, self.tenant
        ) as context:
            await context.session.execute(
                text("SELECT app.provider_usage_finish(:id,:outcome,:duration)"),
                {"id": identity, "outcome": outcome, "duration": duration_ms},
            )


class WorkerMeter:
    """A current source claim, never a caller-selected tenant or Owner identity."""

    def __init__(self, config: "WorkerConfig", tenant: UUID, run: UUID, lease: UUID):
        self.config, self.tenant, self.run, self.lease = config, tenant, run, lease

    def _call(self, query: str, values: dict[str, object]) -> object:
        from fincopilot_api.worker.store import database

        engine = database(self.config)
        try:
            with engine.begin() as db:
                guard = db.execute(
                    text(
                        "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                    )
                ).one()
                if tuple(guard) != (
                    "development",
                    "synthetic",
                    "fincopilot-dev",
                    self.config.instance_id,
                ):
                    raise ProviderError(ErrorCode.DENIED)
                return db.scalar(
                    text(query),
                    {
                        "principal": self.config.principal_id,
                        "tenant": self.tenant,
                        "run": self.run,
                        **values,
                    },
                )
        except DBAPIError as error:
            if getattr(error.orig, "sqlstate", None) == "42501":
                raise ProviderError(ErrorCode.DENIED) from None
            raise UsageUnavailable() from None
        finally:
            engine.dispose()

    async def reserve(self, operation: str, key: UUID) -> UUID:
        result = await asyncio.to_thread(
            self._call,
            "SELECT worker.provider_usage_reserve(:principal,:tenant,:run,:lease,:operation,:key)",
            {"lease": self.lease, "operation": operation, "key": key},
        )
        if not isinstance(result, UUID):
            raise UsageUnavailable(limited=True)
        return result

    async def finish(self, identity: UUID, outcome: str, duration_ms: int) -> None:
        await asyncio.to_thread(
            self._call,
            "SELECT worker.provider_usage_finish(:principal,:tenant,:run,:id,:outcome,:duration)",
            {"id": identity, "outcome": outcome, "duration": duration_ms},
        )


def refresh_workloads(config: "WorkerConfig", tenant: UUID, telemetry: "Telemetry") -> None:
    """Only assigned-principal aggregates; outage is unknown, never fake zero."""
    from fincopilot_api.worker.store import database

    engine = database(config)
    try:
        with engine.begin() as db:
            guard = db.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            ).one()
            if tuple(guard) != ("development", "synthetic", "fincopilot-dev", config.instance_id):
                raise ValueError("Workload target unavailable")
            rows = db.scalar(
                text("SELECT worker.provider_usage_workloads(:principal,:tenant)"),
                {"principal": config.principal_id, "tenant": tenant},
            )
        if not isinstance(rows, list) or len(rows) != 2:
            raise ValueError("Invalid workload observations")
        for row in rows:
            if (
                not isinstance(row, dict)
                or set(row) != {"kind", "count", "oldest"}
                or row["kind"] not in {"sync", "webhook"}
                or type(row["count"]) is not int
            ):
                raise ValueError("Invalid workload observations")
            oldest = None if row["oldest"] is None else float(row["oldest"])
            telemetry.workload(row["kind"], row["count"], oldest)
    except Exception:
        for kind in ("sync", "webhook"):
            telemetry.workload(kind, -1, None)
    finally:
        engine.dispose()
