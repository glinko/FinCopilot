from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.models import Allocation
from sqlalchemy import text

from fincopilot_api import finance
from fincopilot_api.analytics_read_context import AnalyticsReadContext
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.finance_contracts import (
    AccountView,
    AllocationView,
    AllocationWrite,
    BalanceView,
    CashSummary,
    CashSummaryGroup,
    ClassificationView,
    ClassificationWrite,
    TransactionDetail,
    TransactionView,
    money_value,
)
from fincopilot_api.identity import Principal
from fincopilot_api.sessions import require_principal
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import WorkspaceScope, resolve_scope
from fincopilot_api.workspace_routes import SelectedTenant, selected_tenant

router = APIRouter(
    prefix="/api/v1",
    tags=["financial-domain"],
    responses={
        status: {"model": ErrorEnvelope} for status in (400, 401, 403, 404, 409, 422, 500, 503)
    },
)
CurrentUser = Annotated[Principal, Depends(require_principal)]
WorkspaceIDs = Annotated[list[UUID] | None, Query(max_length=100)]


@dataclass
class CashAccumulator:
    total: int = 0
    accounts: int = 0
    valued: int = 0
    oldest: datetime | None = None
    observed: bool = True


@asynccontextmanager
async def operation(
    request: Request,
    principal: Principal,
    mode: Literal["workspace", "unified"],
    ids: list[UUID] | None,
) -> AsyncIterator[tuple[VerifiedTenantTransaction, WorkspaceScope]]:
    try:
        async with browser_tenant_transaction(
            request, principal, selected_tenant(request)
        ) as context:
            yield context, await resolve_scope(context, mode, ids)
    except FinancialAccessDenied:
        raise HTTPException(404) from None
    except FinancialConflict:
        raise HTTPException(409) from None
    except FinancialValidation:
        raise HTTPException(422) from None


async def detail(
    context: AnalyticsReadContext, scope: WorkspaceScope, transaction_id: UUID
) -> TransactionDetail:
    # One PostgreSQL statement snapshot: concurrent corrections cannot mix old
    # source money with a new classification/allocation pointer in the response.
    row = await finance.detail_row(context, scope, transaction_id)
    return TransactionDetail(
        **TransactionView.from_entity(
            finance.transaction_entity(row), context.scope.tenant_id
        ).model_dump(),
        classification=ClassificationView.model_validate(row["classification_data"])
        if row["classification_data"] is not None
        else None,
        active_allocations=AllocationView.model_validate(row["allocation_data"])
        if row["allocation_data"] is not None
        else None,
    )


@router.get("/accounts", response_model=list[AccountView], operation_id="list_financial_accounts")
async def accounts(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> list[AccountView]:
    async with operation(request, principal, mode, workspace_id) as (context, scope):
        return [
            AccountView.from_entity(value, context.scope.tenant_id)
            for value in await finance.list_accounts(context, scope, limit, offset)
        ]


@router.get("/summary/cash", response_model=CashSummary, operation_id="get_cash_summary")
async def cash_summary(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
) -> CashSummary:
    async with operation(request, principal, mode, workspace_id) as (context, scope):
        # The source scope is resolved before this single statement. Account IDs
        # are canonical, and each latest observation contributes at most once.
        rows = (
            (
                await context.session.execute(
                    text("""
            SELECT a.id,a.ownership,a.currency,a.currency_exponent,
                   b.current_minor,b.observed_at
            FROM app.accounts a
            -- Confirmed alternative source copies are provenance, not additional cash.
            LEFT JOIN LATERAL (
                SELECT s.current_minor,s.observed_at FROM app.balance_history s
                WHERE s.tenant_id=a.tenant_id AND s.display_account_id=a.id AND s.source_current
                  AND s.source_workspace_id=a.source_workspace_id
                ORDER BY s.observed_at DESC NULLS LAST,s.recorded_at DESC,s.id DESC LIMIT 1
            ) b ON true
            WHERE a.tenant_id=:tenant
              AND a.source_workspace_id=ANY(CAST(:ids AS uuid[]))
              AND a.id NOT IN (SELECT app.reconciliation_excluded(:tenant,CAST(:ids AS uuid[]),'account'))
              AND a.account_type IN ('checking','savings')
            ORDER BY a.id LIMIT 10001
        """),
                    {"tenant": context.scope.tenant_id, "ids": list(scope.workspace_ids)},
                )
            )
            .mappings()
            .all()
        )
        if len(rows) > 10000:
            raise HTTPException(422, detail="Cash summary exceeds account limit")
        groups: dict[tuple[str, str, int], CashAccumulator] = {}
        for row in rows:
            key = (row["ownership"], row["currency"], row["currency_exponent"])
            group = groups.setdefault(key, CashAccumulator())
            group.accounts += 1
            if row["current_minor"] is not None:
                group.total += row["current_minor"]
                group.valued += 1
            if row["observed_at"] is None:
                group.observed = False
            elif group.oldest is None or row["observed_at"] < group.oldest:
                group.oldest = row["observed_at"]
        return CashSummary(
            tenant_id=context.scope.tenant_id,
            mode=mode,
            workspace_ids=list(scope.workspace_ids),
            groups=[
                CashSummaryGroup.model_validate(
                    dict(
                        ownership=ownership,
                        currency=currency,
                        currency_exponent=exponent,
                        known_current_minor=str(values.total) if values.valued else None,
                        account_count=values.accounts,
                        valued_account_count=values.valued,
                        oldest_observed_at=values.oldest,
                        observation_complete=values.observed,
                    )
                )
                for (ownership, currency, exponent), values in sorted(groups.items())
            ],
        )


@router.get(
    "/accounts/{account_id}", response_model=AccountView, operation_id="get_financial_account"
)
async def account(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    account_id: UUID,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
) -> AccountView:
    async with operation(request, principal, mode, workspace_id) as (context, scope):
        return AccountView.from_entity(
            await finance.get_account(context, scope, account_id), context.scope.tenant_id
        )


@router.get(
    "/accounts/{account_id}/balances",
    response_model=list[BalanceView],
    operation_id="list_balance_observations",
)
async def balances(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    account_id: UUID,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> list[BalanceView]:
    async with operation(request, principal, mode, workspace_id) as (context, scope):
        value = await finance.get_account(context, scope, account_id)
        kind: Literal["cash", "debt", "other"] = (
            "debt"
            if value.details.account_type in {"credit_card", "loan"}
            else "cash"
            if value.details.account_type in {"checking", "savings"}
            else "other"
        )
        rows = (
            (
                await context.session.execute(
                    text(
                        "SELECT * FROM app.balance_history WHERE tenant_id=:tenant AND display_account_id=:id AND source_workspace_id=:workspace ORDER BY recorded_at DESC,id LIMIT :limit OFFSET :offset"
                    ),
                    {
                        "tenant": context.scope.tenant_id,
                        "id": account_id,
                        "workspace": value.source_workspace_id,
                        "limit": limit,
                        "offset": offset,
                    },
                )
            )
            .mappings()
            .all()
        )
        return [
            BalanceView(
                tenant_id=context.scope.tenant_id,
                id=row["id"],
                account_id=account_id,
                balance_kind=kind,
                current=money_value(finance.money(row, "current_minor")),
                available=money_value(finance.money(row, "available_minor")),
                credit_limit=money_value(finance.money(row, "credit_limit_minor")),
                available_credit=money_value(finance.money(row, "available_credit_minor")),
                observed_at=row["observed_at"],
                recorded_at=row["recorded_at"],
                source_account_id=row["account_id"],
                binding_id=row["binding_id"],
                source_current=row["source_current"],
                retrieved_at=row["retrieved_at"],
                timestamp_source=row["timestamp_source"] or "unknown",
                timestamp_precision=row["timestamp_precision"] or "unknown",
                provider_source=row["provider_source"],
                rule_version=row["rule_version"],
            )
            for row in rows
        ]


@router.get(
    "/transactions",
    response_model=list[TransactionView],
    operation_id="list_financial_transactions",
)
async def transactions(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> list[TransactionView]:
    async with operation(request, principal, mode, workspace_id) as (context, scope):
        return [
            TransactionView.from_entity(value, context.scope.tenant_id)
            for value in await finance.list_transactions(context, scope, limit, offset)
        ]


@router.get(
    "/transactions/{transaction_id}",
    response_model=TransactionDetail,
    operation_id="get_financial_transaction",
)
async def transaction(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    transaction_id: UUID,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
) -> TransactionDetail:
    async with operation(request, principal, mode, workspace_id) as (context, scope):
        return await detail(context, scope, transaction_id)


@router.post(
    "/transactions/{transaction_id}/allocations",
    response_model=TransactionDetail,
    operation_id="finalize_transaction_allocations",
)
async def finalize(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    transaction_id: UUID,
    value: AllocationWrite,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
) -> TransactionDetail:
    async with operation(request, principal, mode, workspace_id) as (context, scope):
        await finance.finalize_allocations(
            context,
            scope,
            transaction_id,
            value.source_revision,
            value.allocation_revision,
            tuple(
                Allocation(part.workspace_id, part.amount.domain(), part.purpose)
                for part in value.entries
            ),
        )
        return await detail(context, scope, transaction_id)


@router.post(
    "/transactions/{transaction_id}/classification",
    response_model=TransactionDetail,
    operation_id="classify_transaction",
)
async def classify(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    transaction_id: UUID,
    value: ClassificationWrite,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
) -> TransactionDetail:
    async with operation(request, principal, mode, workspace_id) as (context, scope):
        await finance.classify(
            context,
            scope,
            transaction_id,
            value.source_revision,
            value.classification_revision,
            value.domain(),
        )
        return await detail(context, scope, transaction_id)
