from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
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
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.finance_contracts import (
    AccountView,
    AllocationView,
    AllocationWrite,
    BalanceView,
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

router=APIRouter(prefix="/api/v1",tags=["financial-domain"],responses={status:{"model":ErrorEnvelope} for status in (400,401,403,404,409,422,500,503)})
CurrentUser=Annotated[Principal,Depends(require_principal)]
WorkspaceIDs=Annotated[list[UUID]|None,Query(max_length=100)]


@asynccontextmanager
async def operation(request:Request,principal:Principal,mode:Literal["workspace","unified"],ids:list[UUID]|None) -> AsyncIterator[tuple[VerifiedTenantTransaction,WorkspaceScope]]:
    try:
        async with browser_tenant_transaction(request,principal,selected_tenant(request)) as context:
            yield context,await resolve_scope(context,mode,ids)
    except FinancialAccessDenied:
        raise HTTPException(404) from None
    except FinancialConflict:
        raise HTTPException(409) from None
    except FinancialValidation:
        raise HTTPException(422) from None


async def detail(context:VerifiedTenantTransaction,scope:WorkspaceScope,transaction_id:UUID) -> TransactionDetail:
    # One PostgreSQL statement snapshot: concurrent corrections cannot mix old
    # source money with a new classification/allocation pointer in the response.
    row=await finance.detail_row(context,scope,transaction_id)
    return TransactionDetail(**TransactionView.from_entity(finance.transaction_entity(row),context.scope.tenant_id).model_dump(),
        classification=ClassificationView.model_validate(row["classification_data"]) if row["classification_data"] is not None else None,
        active_allocations=AllocationView.model_validate(row["allocation_data"]) if row["allocation_data"] is not None else None)


@router.get("/accounts",response_model=list[AccountView],operation_id="list_financial_accounts")
async def accounts(request:Request,principal:CurrentUser,tenant:SelectedTenant,workspace_id:WorkspaceIDs=None,mode:Literal["workspace","unified"]="workspace",
                   limit:Annotated[int,Query(ge=1,le=100)]=50,offset:Annotated[int,Query(ge=0,le=10000)]=0) -> list[AccountView]:
    async with operation(request,principal,mode,workspace_id) as (context,scope):
        return [AccountView.from_entity(value,context.scope.tenant_id) for value in await finance.list_accounts(context,scope,limit,offset)]


@router.get("/accounts/{account_id}",response_model=AccountView,operation_id="get_financial_account")
async def account(request:Request,principal:CurrentUser,tenant:SelectedTenant,account_id:UUID,workspace_id:WorkspaceIDs=None,mode:Literal["workspace","unified"]="workspace") -> AccountView:
    async with operation(request,principal,mode,workspace_id) as (context,scope):
        return AccountView.from_entity(await finance.get_account(context,scope,account_id),context.scope.tenant_id)


@router.get("/accounts/{account_id}/balances",response_model=list[BalanceView],operation_id="list_balance_observations")
async def balances(request:Request,principal:CurrentUser,tenant:SelectedTenant,account_id:UUID,workspace_id:WorkspaceIDs=None,mode:Literal["workspace","unified"]="workspace",
                   limit:Annotated[int,Query(ge=1,le=100)]=50,offset:Annotated[int,Query(ge=0,le=10000)]=0) -> list[BalanceView]:
    async with operation(request,principal,mode,workspace_id) as (context,scope):
        value=await finance.get_account(context,scope,account_id)
        kind:Literal["cash","debt","other"]="debt" if value.details.account_type in {"credit_card","loan"} else "cash" if value.details.account_type in {"checking","savings"} else "other"
        rows=(await context.session.execute(text("SELECT * FROM app.balance_snapshots WHERE tenant_id=:tenant AND account_id=:id AND source_workspace_id=:workspace ORDER BY recorded_at DESC,id LIMIT :limit OFFSET :offset"),{"tenant":context.scope.tenant_id,"id":account_id,"workspace":value.source_workspace_id,"limit":limit,"offset":offset})).mappings().all()
        return [BalanceView(tenant_id=context.scope.tenant_id,id=row["id"],account_id=account_id,balance_kind=kind,current=money_value(finance.money(row,"current_minor")),available=money_value(finance.money(row,"available_minor")),
                credit_limit=money_value(finance.money(row,"credit_limit_minor")),available_credit=money_value(finance.money(row,"available_credit_minor")),observed_at=row["observed_at"],recorded_at=row["recorded_at"]) for row in rows]


@router.get("/transactions",response_model=list[TransactionView],operation_id="list_financial_transactions")
async def transactions(request:Request,principal:CurrentUser,tenant:SelectedTenant,workspace_id:WorkspaceIDs=None,mode:Literal["workspace","unified"]="workspace",
                       limit:Annotated[int,Query(ge=1,le=100)]=50,offset:Annotated[int,Query(ge=0,le=10000)]=0) -> list[TransactionView]:
    async with operation(request,principal,mode,workspace_id) as (context,scope):
        return [TransactionView.from_entity(value,context.scope.tenant_id) for value in await finance.list_transactions(context,scope,limit,offset)]


@router.get("/transactions/{transaction_id}",response_model=TransactionDetail,operation_id="get_financial_transaction")
async def transaction(request:Request,principal:CurrentUser,tenant:SelectedTenant,transaction_id:UUID,workspace_id:WorkspaceIDs=None,mode:Literal["workspace","unified"]="workspace") -> TransactionDetail:
    async with operation(request,principal,mode,workspace_id) as (context,scope):
        return await detail(context,scope,transaction_id)


@router.post("/transactions/{transaction_id}/allocations",response_model=TransactionDetail,operation_id="finalize_transaction_allocations")
async def finalize(request:Request,principal:CurrentUser,tenant:SelectedTenant,transaction_id:UUID,value:AllocationWrite,
                   workspace_id:WorkspaceIDs=None,mode:Literal["workspace","unified"]="workspace") -> TransactionDetail:
    async with operation(request,principal,mode,workspace_id) as (context,scope):
        await finance.finalize_allocations(context,scope,transaction_id,value.source_revision,value.allocation_revision,
            tuple(Allocation(part.workspace_id,part.amount.domain(),part.purpose) for part in value.entries))
        return await detail(context,scope,transaction_id)


@router.post("/transactions/{transaction_id}/classification",response_model=TransactionDetail,operation_id="classify_transaction")
async def classify(request:Request,principal:CurrentUser,tenant:SelectedTenant,transaction_id:UUID,value:ClassificationWrite,
                   workspace_id:WorkspaceIDs=None,mode:Literal["workspace","unified"]="workspace") -> TransactionDetail:
    async with operation(request,principal,mode,workspace_id) as (context,scope):
        await finance.classify(context,scope,transaction_id,value.source_revision,value.classification_revision,value.domain())
        return await detail(context,scope,transaction_id)
