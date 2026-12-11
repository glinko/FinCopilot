"""Explicit Sandbox analytics grants and a distinct verified service lifetime.

A service context is never a human authorization transaction. Database guards,
not Python fields or caller-set user/tenant settings, grant every closed read.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal
from uuid import UUID

from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from pydantic import ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api.analytics_scope import AnalyticsQuery
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.tenancy import TenantAccessDenied, TenantScope, VerifiedTenantTransaction


class JobEnrollment(ApiModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)
    principal_id: UUID
    grant_id: UUID
    tenant_id: UUID
    authorizer_id: UUID
    query: AnalyticsQuery
    history_start: date
    history_end: date
    policy_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    rights_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    status: Literal["active", "revoked"]


class JobAttempt(ApiModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)
    principal_id: UUID
    grant_id: UUID
    job_id: UUID
    attempt_id: UUID
    policy_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    expected_generation: str = Field(pattern=r"^[a-f0-9]{64}$")
    evaluated_at: UtcDatetime
    reporting_date: date | None = None
    status: Literal["pending", "running", "completed", "superseded"]


class JobClaim(ApiModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)
    principal_id: UUID
    grant_id: UUID
    job_id: UUID
    claim_id: UUID
    policy_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    expected_generation: str = Field(pattern=r"^[a-f0-9]{64}$")
    evaluated_at: UtcDatetime
    reporting_date: date | None = None
    lease_until: UtcDatetime | None = None
    status: Literal["claimed", "duplicate", "superseded", "suppressed"]


class JobFailure(ApiModel):
    """Closed failure metadata; it never represents completed financial effects."""

    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)
    principal_id: UUID
    grant_id: UUID
    job_id: UUID
    claim_id: UUID
    generation: str = Field(pattern=r"^[a-f0-9]{64}$")
    status: Literal["superseded"]
    failure_code: Literal["scope_denied", "retry_exhausted"]


class JobReceipt(ApiModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)
    principal_id: UUID
    grant_id: UUID
    job_id: UUID
    claim_id: UUID
    generation: str = Field(pattern=r"^[a-f0-9]{64}$")
    revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    status: Literal["completed", "duplicate"]
    completed_at: UtcDatetime


class JobBounds(ApiModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)
    query: AnalyticsQuery
    history_start: date
    history_end: date
    policy_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    authority_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    expected_generation: str = Field(pattern=r"^[a-f0-9]{64}$")
    evaluated_at: UtcDatetime
    reporting_date: date | None = None


@dataclass(frozen=True)
class _Lifetime:
    active: bool = True
    _binding: tuple[object, ...] | None = field(default=None, repr=False)

    @staticmethod
    def _fingerprint(context: VerifiedAnalyticsJobTransaction) -> tuple[object, ...]:
        scope = context.scope
        return (
            scope.user_id,
            scope.tenant_id,
            scope.tenant_version,
            scope.membership_version,
            scope.role,
            context.scope_bounds.model_dump_json(),
        )

    def bind(self, context: VerifiedAnalyticsJobTransaction) -> None:
        if not self.active or self._binding is not None or context._lifetime is not self:
            raise TenantAccessDenied("Analytics lifetime cannot be rebound")
        object.__setattr__(
            self,
            "_binding",
            (
                self,
                context.session,
                context.scope,
                context.scope_bounds,
                context.authorizer_user_id,
                context.executor_principal_id,
                context.grant_id,
                context.job_id,
                context.claim_id,
                self._fingerprint(context),
            ),
        )

    def matches(self, context: VerifiedAnalyticsJobTransaction) -> bool:
        binding = self._binding
        if binding is None:
            return False
        try:
            return (
                binding[0] is self
                and binding[1] is context.session
                and binding[2] is context.scope
                and binding[3] is context.scope_bounds
                and binding[4:9]
                == (
                    context.authorizer_user_id,
                    context.executor_principal_id,
                    context.grant_id,
                    context.job_id,
                    context.claim_id,
                )
                and binding[9] == self._fingerprint(context)
            )
        except (AttributeError, TypeError, ValueError):
            return False

    def deactivate(self) -> None:
        object.__setattr__(self, "active", False)


@dataclass(frozen=True)
class VerifiedAnalyticsJobTransaction:
    session: AsyncSession
    scope: TenantScope
    authorizer_user_id: UUID
    executor_principal_id: UUID
    grant_id: UUID
    job_id: UUID
    claim_id: UUID
    scope_bounds: JobBounds
    _lifetime: _Lifetime = field(repr=False)

    @property
    def principal_id(self) -> UUID:
        return self.executor_principal_id

    @property
    def query(self) -> AnalyticsQuery:
        return self.scope_bounds.query

    @property
    def policy_key(self) -> str:
        return self.scope_bounds.policy_key

    @property
    def evaluated_at(self) -> UtcDatetime:
        return self.scope_bounds.evaluated_at

    @property
    def reporting_date(self) -> date | None:
        return self.scope_bounds.reporting_date

    @property
    def expected_generation(self) -> str:
        return self.scope_bounds.expected_generation

    def require_scope(self, scope: TenantScope) -> None:
        # Human/manual services must never accept this service capability.
        raise TenantAccessDenied("Human authorization is required")

    def require_analytics_scope(self, scope: TenantScope) -> None:
        if (
            type(self._lifetime) is not _Lifetime
            or not self._lifetime.active
            or not self._lifetime.matches(self)
            or not self.session.in_transaction()
            or scope != self.scope
            or self.authorizer_user_id != self.scope.user_id
        ):
            raise TenantAccessDenied("Analytics job scope is unavailable")


async def _scalar(session: AsyncSession, statement: str, values: dict[str, Any]) -> Any:
    try:
        async with session.begin_nested():
            return await session.scalar(text(statement), values)
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if state == "42501":
            raise FinancialAccessDenied("Analytics job access denied") from None
        if state in {"40001", "23505", "40P01", "55P03", "57014"}:
            raise FinancialConflict("Analytics job state changed") from None
        if state in {"23514", "23502", "22P02", "22003"}:
            raise FinancialValidation("Invalid analytics job request") from None
        raise


async def authorize(
    context: VerifiedTenantTransaction,
    *,
    principal_id: UUID,
    query: AnalyticsQuery,
    history_start: date,
    history_end: date,
    policy_key: str,
    request_id: UUID,
    policy_bounds: dict[str, Any] | None = None,
) -> JobEnrollment:
    # Date-only supporting history also authorizes observation instants in the
    # explicit UTC interval [start 00:00Z, end 00:00Z). This is not a reporting
    # calendar or a freshness claim; metric calendars remain separately explicit.
    context.require_scope(context.scope)
    query = AnalyticsQuery.model_validate(query.model_dump())
    if (
        query.basis != "account_activity"
        or query.account_ids is None
        or len(query.account_ids) > 25
    ):
        raise FinancialValidation("Explicit bounded analytics accounts required")
    value = await _scalar(
        context.session,
        "SELECT app.analytics_job_authorize(:principal,CAST(:query AS jsonb),:first,:last,:policy,:request)",
        {
            "principal": principal_id,
            "query": json.dumps(
                {"query": query.model_dump(mode="json"), "policy_bounds": policy_bounds},
                default=str,
            )
            if policy_bounds is not None
            else query.model_dump_json(),
            "first": history_start,
            "last": history_end,
            "policy": policy_key,
            "request": request_id,
        },
    )
    result = JobEnrollment.model_validate(value)
    if result.tenant_id != context.scope.tenant_id or result.authorizer_id != context.scope.user_id:
        raise FinancialAccessDenied("Analytics enrollment scope denied")
    return result


async def revoke(
    context: VerifiedTenantTransaction, grant_id: UUID, request_id: UUID
) -> JobEnrollment:
    context.require_scope(context.scope)
    return JobEnrollment.model_validate(
        await _scalar(
            context.session,
            "SELECT app.analytics_job_revoke(:grant,:request)",
            {"grant": grant_id, "request": request_id},
        )
    )


async def schedule(
    factory: async_sessionmaker[AsyncSession],
    principal_id: UUID,
    grant_id: UUID,
    attempt_id: UUID,
    policy_key: str,
    reporting_date: date | None = None,
) -> JobAttempt:
    async with factory() as session, session.begin():
        return JobAttempt.model_validate(
            await _scalar(
                session,
                "SELECT worker.analytics_job_schedule(:principal,:grant,:attempt,:policy,:reporting)",
                {
                    "principal": principal_id,
                    "grant": grant_id,
                    "attempt": attempt_id,
                    "policy": policy_key,
                    "reporting": reporting_date,
                },
            )
        )


async def claim(
    factory: async_sessionmaker[AsyncSession], principal_id: UUID, grant_id: UUID, job_id: UUID
) -> JobClaim:
    async with factory() as session, session.begin():
        return JobClaim.model_validate(
            await _scalar(
                session,
                "SELECT worker.analytics_job_claim(:principal,:grant,:job)",
                {"principal": principal_id, "grant": grant_id, "job": job_id},
            )
        )


async def candidates(
    factory: async_sessionmaker[AsyncSession], principal_id: UUID, limit: int = 25
) -> tuple[dict[str, Any], ...]:
    async with factory() as session, session.begin():
        value = await _scalar(
            session,
            "SELECT worker.analytics_job_candidates(:principal,:limit)",
            {"principal": principal_id, "limit": limit},
        )
        if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
            raise FinancialValidation("Invalid analytics scheduling metadata")
        return tuple(value)


@asynccontextmanager
async def analytics_job_transaction(
    factory: async_sessionmaker[AsyncSession],
    principal_id: UUID,
    grant_id: UUID,
    job_id: UUID,
    claim_id: UUID,
) -> AsyncIterator[VerifiedAnalyticsJobTransaction]:
    lifetime = _Lifetime()
    async with factory() as session, session.begin():
        # Financial preflight and closed projections use one database snapshot.
        # The final epoch row lock detects any later committed source mutation.
        await session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
        values = {"principal": principal_id, "grant": grant_id, "job": job_id, "claim": claim_id}
        raw = await _scalar(
            session, "SELECT worker.analytics_job_open(:principal,:grant,:job,:claim)", values
        )
        if not isinstance(raw, dict):
            raise FinancialAccessDenied("Analytics job context denied")
        try:
            scope = TenantScope(
                UUID(raw["authorizer_id"]),
                UUID(raw["tenant_id"]),
                raw["tenant_version"],
                raw["membership_version"],
                raw["role"],
            )
            if (
                UUID(raw["principal_id"]),
                UUID(raw["grant_id"]),
                UUID(raw["job_id"]),
                UUID(raw["claim_id"]),
            ) != (principal_id, grant_id, job_id, claim_id):
                raise FinancialAccessDenied("Analytics job context denied")
            context = VerifiedAnalyticsJobTransaction(
                session,
                scope,
                scope.user_id,
                principal_id,
                grant_id,
                job_id,
                claim_id,
                JobBounds.model_validate(raw["bounds"]),
                lifetime,
            )
            lifetime.bind(context)
            yield context
        finally:
            lifetime.deactivate()
            # SQL context entries are transaction-bound. A crash/rollback erases
            # the entry; an ordinary committed execution explicitly removes it.
            if session.is_active:
                await session.execute(text("SELECT worker.analytics_job_close()"))


async def complete(context: VerifiedAnalyticsJobTransaction, rebuild_digest: str) -> JobReceipt:
    context.require_analytics_scope(context.scope)
    result = JobReceipt.model_validate(
        await _scalar(
            context.session,
            "SELECT worker.analytics_job_complete(:revision)",
            {"revision": rebuild_digest},
        )
    )
    if (result.principal_id, result.grant_id, result.job_id, result.claim_id) != (
        context.executor_principal_id,
        context.grant_id,
        context.job_id,
        context.claim_id,
    ):
        raise FinancialAccessDenied("Analytics job receipt denied")
    return result


async def pending(
    factory: async_sessionmaker[AsyncSession], principal_id: UUID, limit: int = 25
) -> tuple[JobAttempt, ...]:
    async with factory() as session, session.begin():
        value = await _scalar(
            session,
            "SELECT worker.analytics_job_pending(:principal,:limit)",
            {"principal": principal_id, "limit": limit},
        )
        if not isinstance(value, list):
            raise FinancialValidation("Invalid analytics pending metadata")
        return tuple(JobAttempt.model_validate(row) for row in value)


async def fail(
    factory: async_sessionmaker[AsyncSession],
    principal_id: UUID,
    grant_id: UUID,
    job_id: UUID,
    claim_id: UUID,
    failure_code: Literal["scope_denied", "retry_exhausted"],
) -> JobFailure:
    """Close one current claimed generation after its failed effects rolled back.

    Missing registry policies are deliberately not terminal failures. The
    dedicated service must retain its actual current rights and exact lease;
    a stale/forged hint cannot suppress another job or a newer source generation.
    """
    async with factory() as session, session.begin():
        return JobFailure.model_validate(
            await _scalar(
                session,
                "SELECT worker.analytics_job_fail(:principal,:grant,:job,:claim,:code)",
                {
                    "principal": principal_id,
                    "grant": grant_id,
                    "job": job_id,
                    "claim": claim_id,
                    "code": failure_code,
                },
            )
        )
