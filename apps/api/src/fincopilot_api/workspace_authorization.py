"""Workspace permissions within one verified organization transaction."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import text

from fincopilot_api.analytics_read_context import (
    AnalyticsReadContext,
    reader_execute,
    require_reader,
)
from fincopilot_api.authorization import permits
from fincopilot_api.tenancy import TenantScope, VerifiedTenantTransaction


@dataclass(frozen=True)
class WorkspaceScope:
    tenant: TenantScope
    mode: Literal["workspace", "unified"]
    workspace_ids: tuple[UUID, ...]


async def authorize_workspace(
    context: VerifiedTenantTransaction, workspace_id: UUID, action: str
) -> None:
    context.require_scope(context.scope)
    role = (
        await context.session.execute(
            text(
                "SELECT m.role::text FROM app.memberships m JOIN app.workspaces w "
                "ON (w.tenant_id,w.id)=(m.tenant_id,m.workspace_id) "
                "WHERE w.tenant_id=:tenant AND w.id=:id AND w.owner_user_id=:user AND m.user_id=:user"
            ),
            {"tenant": context.scope.tenant_id, "id": workspace_id, "user": context.scope.user_id},
        )
    ).scalar_one_or_none()
    if role is None or not permits(role, action):
        raise HTTPException(404)


async def resolve_scope(
    context: VerifiedTenantTransaction,
    mode: Literal["workspace", "unified"],
    requested: list[UUID] | None,
) -> WorkspaceScope:
    context.require_scope(context.scope)
    if requested is not None:
        requested = list(dict.fromkeys(requested))
    if mode == "workspace" and (not requested or len(requested) != 1):
        raise HTTPException(400)
    if requested is not None and not 1 <= len(requested) <= 100:
        raise HTTPException(400)
    query = (
        "SELECT w.id FROM app.workspaces w JOIN app.memberships m "
        "ON (w.tenant_id,w.id)=(m.tenant_id,m.workspace_id) "
        "WHERE w.tenant_id=:tenant AND w.owner_user_id=:user AND m.user_id=:user AND m.role='Owner' "
    )
    params: dict[str, object] = {"tenant": context.scope.tenant_id, "user": context.scope.user_id}
    if requested is not None:
        query += "AND w.id=ANY(CAST(:ids AS uuid[])) "
        params["ids"] = requested
    rows = (
        (await context.session.execute(text(query + "ORDER BY w.id LIMIT 101"), params))
        .scalars()
        .all()
    )
    if len(rows) > 100:
        raise HTTPException(400)
    if requested is not None and set(rows) != set(requested):
        raise HTTPException(404)
    return WorkspaceScope(context.scope, mode, tuple(rows))


def authorize_source(
    context: VerifiedTenantTransaction, scope: WorkspaceScope, workspace_id: UUID
) -> None:
    context.require_scope(scope.tenant)
    if workspace_id not in scope.workspace_ids:
        raise HTTPException(404)


async def resolve_read_scope(
    context: AnalyticsReadContext,
    mode: Literal["workspace", "unified"],
    requested: list[UUID] | None,
) -> WorkspaceScope:
    """Resolve an independently authorized reader without widening human helpers."""
    require_reader(context)
    if requested is not None:
        requested = list(dict.fromkeys(requested))
    if mode == "workspace" and (not requested or len(requested) != 1):
        raise HTTPException(400)
    if requested is not None and not 1 <= len(requested) <= 100:
        raise HTTPException(400)
    query = (
        "SELECT w.id FROM app.workspaces w JOIN app.memberships m "
        "ON (w.tenant_id,w.id)=(m.tenant_id,m.workspace_id) "
        "WHERE w.tenant_id=:tenant AND w.owner_user_id=:user AND m.user_id=:user AND m.role='Owner' "
    )
    params: dict[str, object] = {
        "tenant": context.scope.tenant_id,
        "user": context.scope.user_id,
        "ids": requested,
    }
    if requested is not None:
        query += "AND w.id=ANY(CAST(:ids AS uuid[])) "
    rows = (
        (
            await reader_execute(
                context, "workspace_scope", text(query + "ORDER BY w.id LIMIT 101"), params
            )
        )
        .scalars()
        .all()
    )
    if len(rows) > 100:
        raise HTTPException(400)
    if requested is not None and set(rows) != set(requested):
        raise HTTPException(404)
    return WorkspaceScope(context.scope, mode, tuple(rows))


def authorize_read_source(
    context: AnalyticsReadContext, scope: WorkspaceScope, workspace_id: UUID
) -> None:
    require_reader(context, scope.tenant)
    if workspace_id not in scope.workspace_ids:
        raise HTTPException(404)
