"""Protected Sandbox action authentication, jobs and authenticated encrypted exports."""

from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import field_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api import privacy_stepup
from fincopilot_api.contracts import ApiModel, ErrorEnvelope, UtcDatetime
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.privacy_lifecycle import transaction
from fincopilot_api.privacy_lifecycle_contracts import PrivacyAction, PrivacyJob, PrivacyJobPage
from fincopilot_api.privacy_storage import PrivacyUnavailable
from fincopilot_api.sessions import TRANSACTION_COOKIE
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/privacy",
    tags=["privacy-lifecycle"],
    responses={status: {"model": ErrorEnvelope} for status in (400, 401, 403, 404, 409, 422, 503)},
)


async def deliver(request: Request, principal: CurrentUser, tenant: UUID, identity: UUID) -> None:
    from fincopilot_api.worker.privacy import PrivacyHint, PrivacyPublisher

    async with transaction(request, principal, tenant) as (service, context):
        if service.control.broker_url is None:
            return  # Explicit default-off delivery; the durable job remains queued.
        row = await context.session.scalar(
            text("SELECT app.privacy_claim(:tenant,:id,:claim)"),
            {"tenant": tenant, "id": identity, "claim": uuid4()},
        )
        if row is None:
            return
        hint = PrivacyHint.model_validate({"version": 1, **row})
        broker = service.control.broker_url.get_secret_value()
    # Never hold financial/session/journal locks during a broker network call.
    try:
        await PrivacyPublisher(broker).publish(hint)
    except Exception:
        async with transaction(request, principal, tenant) as (_, context):
            await context.session.execute(
                text("SELECT app.privacy_delivery_uncertain(:id,:claim)"),
                {"id": identity, "claim": hint.claim_id},
            )
        raise PrivacyUnavailable() from None


class AuthorizeAction(PrivacyAction):
    confirmed: Literal[True]

    @field_validator("confirmed", mode="before")
    @classmethod
    def explicit_confirmation(cls, value: object) -> object:
        if value is not True:
            raise ValueError("Explicit confirmation required")
        return value


class AuthorizationRedirect(ApiModel):
    authorization_url: str


class ReadyPrivacyAction(ApiModel):
    tenant_id: UUID
    action: PrivacyAction
    expires_at: UtcDatetime


def failure(error: Exception) -> HTTPException:
    if isinstance(error, DBAPIError):
        state = getattr(error.orig, "sqlstate", None)
        return HTTPException(
            404
            if state == "42501"
            else 409
            if state in {"40001", "23505", "40P01"}
            else 422
            if state in {"23514", "22P02"}
            else 503
        )
    return HTTPException(503)


@router.post(
    "/authorize", response_model=AuthorizationRedirect, operation_id="authorize_privacy_action"
)
async def authorize(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: AuthorizeAction,
    response: Response,
) -> AuthorizationRedirect:
    try:
        action = PrivacyAction.model_validate(value.model_dump(exclude={"confirmed"}))
        async with transaction(request, principal, tenant) as (service, context):
            await service.authorize(context, action)
            location = await privacy_stepup.begin(request, principal, tenant, action)
            response.set_cookie(
                TRANSACTION_COOKIE,
                request.state.privacy_browser_transaction,
                max_age=300,
                httponly=True,
                secure=request.app.state.settings.secure_cookies,
                samesite="lax",
                path="/",
            )
            return AuthorizationRedirect(authorization_url=location)
    except (DBAPIError, PrivacyUnavailable, OSError) as error:
        raise failure(error) from None


@router.get("/action", response_model=ReadyPrivacyAction, operation_id="current_privacy_action")
async def action(
    request: Request, principal: CurrentUser, tenant: SelectedTenant
) -> ReadyPrivacyAction:
    try:
        async with transaction(request, principal, tenant):
            value, expires = await privacy_stepup.ready(request, principal, tenant)
            return ReadyPrivacyAction(tenant_id=tenant, action=value, expires_at=expires)
    except (DBAPIError, PrivacyUnavailable, OSError) as error:
        raise failure(error) from None


@router.post(
    "/jobs", response_model=PrivacyJob, operation_id="request_privacy_job", status_code=202
)
async def submitting(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: PrivacyAction
) -> PrivacyJob:
    try:
        async with transaction(request, principal, tenant) as (service, context):
            job = await service.submit(context, request, principal, value)
    except (DBAPIError, PrivacyUnavailable, OSError) as error:
        raise failure(error) from None
    try:
        await deliver(request, principal, tenant, job.id)
    except Exception:
        # A committed request remains durable when publication/ACK is uncertain.
        # It is never reported ready/completed by delivery alone. The same job
        # can be retried after the existing claim expires, without new action.
        pass
    try:
        async with transaction(request, principal, tenant) as (service, context):
            return await service.get(context, job.id)
    except (DBAPIError, PrivacyUnavailable, OSError) as error:
        raise failure(error) from None


@router.post(
    "/jobs/{job_id}/dispatch",
    response_model=PrivacyJob,
    operation_id="retry_privacy_job_delivery",
    status_code=202,
)
async def retry_delivery(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, job_id: UUID
) -> PrivacyJob:
    try:
        await deliver(request, principal, tenant, job_id)
        async with transaction(request, principal, tenant) as (service, context):
            return await service.get(context, job_id)
    except (DBAPIError, PrivacyUnavailable, OSError) as error:
        raise failure(error) from None
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503) from None


@router.get("/jobs", response_model=PrivacyJobPage, operation_id="list_privacy_jobs")
async def listing(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    limit: Annotated[int, Query(ge=1, le=25)] = 25,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> PrivacyJobPage:
    try:
        async with transaction(request, principal, tenant) as (service, context):
            return await service.listing(context, limit, offset)
    except (DBAPIError, PrivacyUnavailable, OSError) as error:
        raise failure(error) from None


@router.get("/jobs/{job_id}", response_model=PrivacyJob, operation_id="read_privacy_job")
async def reading(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, job_id: UUID
) -> PrivacyJob:
    try:
        async with transaction(request, principal, tenant) as (service, context):
            return await service.get(context, job_id)
    except (DBAPIError, PrivacyUnavailable, OSError) as error:
        raise failure(error) from None


@router.get(
    "/jobs/{job_id}/download",
    operation_id="download_privacy_export",
    response_class=Response,
    responses={
        200: {
            "content": {"application/x-ndjson": {"schema": {"type": "string", "format": "binary"}}}
        }
    },
)
async def downloading(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, job_id: UUID
) -> Response:
    try:
        # Commit expiry cleanup before denying the download; raising inside the
        # cleanup transaction would roll deletion back. A second transaction
        # independently revalidates current authorization before decryption.
        async with transaction(request, principal, tenant) as (service, context):
            receipt = await service.get(context, job_id)
        if receipt.status != "ready":
            raise HTTPException(409)
        async with transaction(request, principal, tenant) as (service, context):
            data = await service.download(context, job_id)
        return Response(
            data,
            media_type="application/x-ndjson",
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Disposition": f'attachment; filename="financial-export-{job_id}.jsonl"',
            },
        )
    except (DBAPIError, PrivacyUnavailable, OSError) as error:
        raise failure(error) from None
