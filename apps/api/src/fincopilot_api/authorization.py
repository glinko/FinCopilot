"""Legacy workspace boundary; verified organization context lives in tenancy.py."""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api.database import session_scope
from fincopilot_api.identity import Principal

WorkspaceAction = Literal["read_metadata", "manage_settings", "read_source"]


def permits(role: str, action: str) -> bool:
    return role == "Owner" and action in {"read_metadata", "manage_settings", "read_source"}


@dataclass(frozen=True)
class TenantTransaction:
    session: AsyncSession
    user_id: UUID


@dataclass(frozen=True)
class AuthorizedScope:
    user_id: UUID
    mode: Literal["workspace", "unified"]
    workspace_ids: tuple[UUID, ...]


@asynccontextmanager
async def tenant_transaction(factory: async_sessionmaker[AsyncSession], principal: Principal) -> AsyncIterator[TenantTransaction]:
    async with session_scope(factory) as session:
        async with session.begin():
            await session.execute(text("SELECT set_config('fincopilot.user_id',:user_id,true)"), {"user_id": str(principal.id)})
            yield TenantTransaction(session, principal.id)


async def authorize_workspace(context: TenantTransaction, workspace_id: UUID, action: WorkspaceAction) -> None:
    role = (await context.session.execute(text(
        "SELECT m.role::text FROM app.memberships m JOIN app.workspaces w ON w.id=m.workspace_id "
        "WHERE w.id=:id AND w.owner_user_id=:user AND m.user_id=:user"
    ), {"id": workspace_id, "user": context.user_id})).scalar_one_or_none()
    if role is None or not permits(role, action):
        raise HTTPException(404)


async def resolve_scope(context: TenantTransaction, mode: Literal["workspace", "unified"], requested: list[UUID] | None) -> AuthorizedScope:
    if requested is not None:
        requested = list(dict.fromkeys(requested))
    if mode == "workspace" and (not requested or len(requested) != 1):
        raise HTTPException(400)
    if requested is not None and not 1 <= len(requested) <= 100:
        raise HTTPException(400)
    query = (
        "SELECT w.id FROM app.workspaces w JOIN app.memberships m ON m.workspace_id=w.id "
        "WHERE w.owner_user_id=:user AND m.user_id=:user AND m.role='Owner' "
    )
    params: dict[str, object] = {"user": context.user_id}
    if requested is not None:
        query += "AND w.id=ANY(CAST(:ids AS uuid[])) "
        params["ids"] = requested
    rows = (await context.session.execute(text(query+"ORDER BY w.id LIMIT 101"), params)).scalars().all()
    if len(rows) > 100:
        raise HTTPException(400)
    if requested is not None and set(rows) != set(requested):
        raise HTTPException(404)
    return AuthorizedScope(context.user_id, mode, tuple(rows))


def authorize_source(context: TenantTransaction, scope: AuthorizedScope, source_workspace_id: UUID) -> None:
    # A destination/allocation is deliberately not an input or access grant.
    if scope.user_id != context.user_id or source_workspace_id not in scope.workspace_ids:
        raise HTTPException(404)
