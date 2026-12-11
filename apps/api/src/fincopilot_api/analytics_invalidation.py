"""Opaque current-Owner invalidation snapshots; never cached financial results."""

import re
from typing import Annotated, Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialValidation
from pydantic import ConfigDict, Field, model_validator

from fincopilot_api.analytics_scope import require, scalar
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.tenancy import VerifiedTenantTransaction

Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Revision = Annotated[int, Field(strict=True, ge=0, le=9223372036854775807)]


class WorkspaceInvalidation(ApiModel):
    model_config = ConfigDict(frozen=True)

    workspace_id: UUID
    revision: Revision


class InvalidationSnapshot(ApiModel):
    model_config = ConfigDict(frozen=True)

    tenant_id: UUID
    actor_id: UUID
    authority_revision: Digest
    configuration_revision: Revision
    restore_epoch: UUID
    workspaces: tuple[WorkspaceInvalidation, ...] = Field(min_length=1, max_length=100)
    revision: Digest

    @model_validator(mode="after")
    def unique_workspaces(self) -> "InvalidationSnapshot":
        ids = tuple(row.workspace_id for row in self.workspaces)
        if ids != tuple(sorted(set(ids))):
            raise ValueError("Invalid invalidation inventory")
        return self


class InvalidationReceipt(ApiModel):
    model_config = ConfigDict(frozen=True)

    tenant_id: UUID
    actor_id: UUID
    request_id: UUID
    query_key: Digest
    generation: Digest
    revision: Digest
    status: Literal["completed", "duplicate"]
    completed_at: UtcDatetime


def _ids(context: VerifiedTenantTransaction, workspace_ids: tuple[UUID, ...]) -> list[UUID]:
    require(context)
    if (
        type(workspace_ids) is not tuple
        or not 1 <= len(workspace_ids) <= 100
        or any(type(value) is not UUID for value in workspace_ids)
        or len(set(workspace_ids)) != len(workspace_ids)
    ):
        raise FinancialValidation("Explicit bounded workspace selection required")
    return sorted(workspace_ids)


def _same_actor(
    context: VerifiedTenantTransaction, value: InvalidationSnapshot | InvalidationReceipt
) -> None:
    if value.tenant_id != context.scope.tenant_id or value.actor_id != context.scope.user_id:
        raise FinancialAccessDenied("Invalidation scope denied")


def _request(
    query_key: str, expected_digest: str, request_id: UUID, revision: str | None = None
) -> None:
    if (
        type(request_id) is not UUID
        or any(
            type(value) is not str or re.fullmatch(r"[a-f0-9]{64}", value) is None
            for value in (query_key, expected_digest)
        )
        or (
            revision is not None
            and (type(revision) is not str or re.fullmatch(r"[a-f0-9]{64}", revision) is None)
        )
    ):
        raise FinancialValidation("Explicit rebuild request identity required")


async def snapshot_owner(
    context: VerifiedTenantTransaction, workspace_ids: tuple[UUID, ...]
) -> InvalidationSnapshot:
    ids = _ids(context, workspace_ids)
    value = InvalidationSnapshot.model_validate(
        await scalar(
            context,
            "SELECT app.analytics_invalidation_owner(CAST(:ids AS uuid[]))",
            {"ids": ids},
        )
    )
    _same_actor(context, value)
    if tuple(row.workspace_id for row in value.workspaces) != tuple(ids):
        raise FinancialAccessDenied("Invalidation selection denied")
    return value


async def lookup_owner(
    context: VerifiedTenantTransaction,
    workspace_ids: tuple[UUID, ...],
    query_key: str,
    expected_digest: str,
    request_id: UUID,
) -> InvalidationReceipt | None:
    _request(query_key, expected_digest, request_id)
    raw = await scalar(
        context,
        "SELECT app.analytics_invalidation_checkpoint(CAST(:ids AS uuid[]),:query,:expected,:request)",
        {
            "ids": _ids(context, workspace_ids),
            "query": query_key,
            "expected": expected_digest,
            "request": request_id,
        },
    )
    if raw is None:
        return None
    value = InvalidationReceipt.model_validate(raw)
    _same_actor(context, value)
    if (
        value.request_id != request_id
        or value.query_key != query_key
        or value.generation != expected_digest
        or value.status != "duplicate"
    ):
        raise FinancialAccessDenied("Invalidation receipt denied")
    return value


async def complete_owner(
    context: VerifiedTenantTransaction,
    workspace_ids: tuple[UUID, ...],
    query_key: str,
    expected_digest: str,
    rebuild_digest: str,
    request_id: UUID,
) -> InvalidationReceipt:
    _request(query_key, expected_digest, request_id, rebuild_digest)
    value = InvalidationReceipt.model_validate(
        await scalar(
            context,
            "SELECT app.analytics_invalidation_complete(CAST(:ids AS uuid[]),:query,:expected,:revision,:request)",
            {
                "ids": _ids(context, workspace_ids),
                "query": query_key,
                "expected": expected_digest,
                "revision": rebuild_digest,
                "request": request_id,
            },
        )
    )
    _same_actor(context, value)
    if (
        value.request_id != request_id
        or value.query_key != query_key
        or value.generation != expected_digest
        or value.revision != rebuild_digest
    ):
        raise FinancialAccessDenied("Invalidation receipt denied")
    return value
