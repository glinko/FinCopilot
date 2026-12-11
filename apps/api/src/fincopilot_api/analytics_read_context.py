"""A narrow verified financial reader; this interface never authorizes mutations.

Human contexts and independently verified analytics jobs have separate lifetimes.
The service implementation deliberately refuses the human ``require_scope``
method. Database job guards remain authoritative for every repository operation.
"""

from typing import Any, Protocol

from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from sqlalchemy import Result, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import TextClause

from fincopilot_api.tenancy import TenantAccessDenied, TenantScope, VerifiedTenantTransaction


class AnalyticsReadContext(Protocol):
    @property
    def session(self) -> AsyncSession: ...

    @property
    def scope(self) -> TenantScope: ...

    def require_analytics_scope(self, scope: TenantScope) -> None: ...


def require_reader(context: AnalyticsReadContext, scope: TenantScope | None = None) -> None:
    try:
        context.require_analytics_scope(scope or context.scope)
    except TenantAccessDenied:
        raise FinancialAccessDenied("Analytics access denied") from None


def service_reader(context: AnalyticsReadContext) -> bool:
    """Dispatch only; this predicate is not a database capability or grant."""
    require_reader(context)
    return not isinstance(context, VerifiedTenantTransaction)


async def reader_scalar(
    context: AnalyticsReadContext, statement: str | TextClause, values: dict[str, object]
) -> Any:
    """Execute a canonical fixed-function call under the independently checked reader.

    Service SQL permissions expose only the closed readers and protected derived
    writers. No table SELECT, caller SQL, callback or human mutation is granted.
    """
    require_reader(context)
    if service_reader(context):
        # These human stable/helper entry points remain byte-for-byte intact.
        # The service uses only their fixed, separately guarded closed wrappers.
        sql = statement if isinstance(statement, str) else statement.text
        for name in ("reconciliation_current", "contribution_inputs"):
            sql = sql.replace("app." + name + "(", "worker.analytics_job_" + name + "(")
        statement = sql
    try:
        async with context.session.begin_nested():
            return await context.session.scalar(
                text(statement) if isinstance(statement, str) else statement, values
            )
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if state == "42501":
            raise FinancialAccessDenied("Analytics access denied") from None
        if state in {"40001", "23505", "40P01", "55P03", "57014"}:
            raise FinancialConflict("Analytics state unavailable") from None
        if state in {"23514", "23502", "22P02", "22003"}:
            raise FinancialValidation("Invalid analytics input") from None
        raise


_READERS = {
    "workspace_scope": "SELECT * FROM worker.analytics_job_workspace_scope(CAST(:ids AS uuid[]))",
    "workspace_kinds": "SELECT * FROM worker.analytics_job_workspace_kinds(CAST(:ids AS uuid[]))",
    "accounts": "SELECT * FROM worker.analytics_job_accounts(CAST(:ids AS uuid[]),CAST(:accounts AS uuid[]),:currency)",
    "transaction_detail": "SELECT * FROM worker.analytics_job_transaction_detail(CAST(:ids AS uuid[]),:id)",
    "owner_headers": "SELECT * FROM worker.analytics_job_owner_headers(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:cursor,:limit)",
    "quality_accounts": "SELECT * FROM worker.analytics_job_quality_accounts(CAST(:workspaces AS uuid[]),CAST(:selected_accounts AS uuid[]),:selected_currency)",
    "quality_records": "SELECT * FROM worker.analytics_job_quality_records(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]))",
    "enrichment_metadata": "SELECT * FROM worker.analytics_job_enrichment_metadata(:target,:revision)",
    "cash_accounts": "SELECT * FROM worker.analytics_job_cash_accounts(CAST(:ids AS uuid[]))",
    "balance_observations": "SELECT * FROM worker.analytics_job_balance_observations(:account,:source,:binding,:start,:end,:mode)",
    "balance_choice": "SELECT * FROM worker.analytics_job_balance_choice(:account)",
    "balance_route": "SELECT * FROM worker.analytics_job_balance_route(:account)",
    "balance_source_control": "SELECT * FROM worker.analytics_job_balance_source_control(:source)",
    "liquidity_accounts": "SELECT * FROM worker.analytics_job_liquidity_accounts(CAST(:accounts AS uuid[]))",
    "liquidity_observation_source": "SELECT * FROM worker.analytics_job_liquidity_observation_source(:id,:account)",
}


async def reader_execute(
    context: AnalyticsReadContext,
    operation: str,
    human_statement: TextClause,
    values: dict[str, object],
) -> Result[Any]:
    """Dispatch an enumerated minimal projection; service ignores the human SQL."""
    require_reader(context)
    if not service_reader(context):
        return await context.session.execute(human_statement, values)
    statement = _READERS.get(operation)
    if statement is None:
        raise FinancialAccessDenied("Analytics reader operation denied")
    defaults: dict[str, object] = {
        "accounts": None,
        "currency": None,
        "selected_accounts": None,
        "selected_currency": None,
        "cursor": None,
        "source": None,
        "binding": None,
        "start": None,
        "end": None,
    }
    bound = {**defaults, **values}
    if operation == "accounts":
        if "workspaces" in values:
            bound["ids"], bound["accounts"] = values["workspaces"], values["ids"]
        elif "id" in values:
            bound["accounts"] = [values["id"]]
    return await context.session.execute(text(statement), bound)
