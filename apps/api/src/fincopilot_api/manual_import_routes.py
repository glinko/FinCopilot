"""Synthetic manual sources use the existing current BFF/tenant/Owner boundary."""

from collections.abc import AsyncIterator, Callable, Coroutine
from contextlib import asynccontextmanager
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.routing import APIRoute
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from sqlalchemy.exc import DBAPIError

from fincopilot_api import manual_import
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.finance_contracts import AccountView
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.manual_import_contracts import (
    MAX_BYTES,
    CsvConfirmRequest,
    CsvImportReceipt,
    CsvPreview,
    CsvPreviewRequest,
    ManualAccountCreate,
)
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_routes import SelectedTenant


class BoundedManualRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        original = super().get_route_handler()

        async def bounded(request: Request) -> Response:
            # Bound the actual stream before FastAPI reads/decodes a JSON body.
            # Worst-case JSON escaping plus small mapping envelope is bounded too.
            content = bytearray()
            async for chunk in request.stream():
                if len(content) + len(chunk) > MAX_BYTES * 6 + 16384:
                    raise HTTPException(413)
                content.extend(chunk)
            request._body = bytes(content)
            return await original(request)

        return bounded


router = APIRouter(
    prefix="/api/v1/manual",
    tags=["manual-sources"],
    route_class=BoundedManualRoute,
    responses={status: {"model": ErrorEnvelope} for status in (401, 403, 404, 409, 413, 422, 503)},
)


@asynccontextmanager
async def operation(
    request: Request, principal: CurrentUser, tenant: SelectedTenant
) -> AsyncIterator[VerifiedTenantTransaction]:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            yield context
    except FinancialAccessDenied:
        raise HTTPException(404) from None
    except FinancialConflict:
        raise HTTPException(409) from None
    except FinancialValidation:
        raise HTTPException(422) from None
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        raise HTTPException(
            404
            if state == "42501"
            else 409
            if state in {"40001", "23505", "40P01"}
            else 422
            if state in {"23514", "23502", "23503", "22P02", "22003"}
            else 503
        ) from None


@router.post(
    "/accounts", response_model=AccountView, operation_id="create_manual_account", status_code=201
)
async def account(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: ManualAccountCreate
) -> AccountView:
    async with operation(request, principal, tenant) as context:
        return await manual_import.create_account(context, value)


@router.post("/csv/preview", response_model=CsvPreview, operation_id="preview_manual_csv")
async def preview(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: CsvPreviewRequest
) -> CsvPreview:
    async with operation(request, principal, tenant) as context:
        return await manual_import.preview(context, value)


@router.post("/csv/confirm", response_model=CsvImportReceipt, operation_id="confirm_manual_csv")
async def confirm(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: CsvConfirmRequest
) -> CsvImportReceipt:
    async with operation(request, principal, tenant) as context:
        return await manual_import.confirm(context, value)
