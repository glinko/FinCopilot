"""Approved synthetic privacy lifecycle; explicit current authority at every boundary."""

import base64
import hashlib
import json
import os
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import HTTPException, Request
from sqlalchemy import Connection, Engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api import privacy_stepup
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.database import session_scope
from fincopilot_api.identity import Principal
from fincopilot_api.privacy_lifecycle_contracts import PrivacyAction, PrivacyJob, PrivacyJobPage
from fincopilot_api.privacy_storage import (
    ArtifactCipher,
    JournalHead,
    PrivacyControl,
    PrivacyUnavailable,
    SuppressionIntent,
    SuppressionJournal,
    context_for,
    load_control,
)
from fincopilot_api.settings import Settings
from fincopilot_api.tenancy import VerifiedTenantTransaction


def control_for(settings: Settings) -> PrivacyControl:
    if settings.privacy_control_file is None:
        raise PrivacyUnavailable()
    control = load_control(
        settings.privacy_control_file,
        forbidden_keys=(
            settings.session_encryption_key.get_secret_value(),
            settings.oidc_client_secret.get_secret_value(),
        ),
    )
    if control.instance_id != settings.instance_id:
        raise PrivacyUnavailable()
    return control


def operation_id(tenant: UUID, actor: UUID, request: UUID, kind: str = "action") -> UUID:
    return uuid5(NAMESPACE_URL, f"fincopilot/privacy/{kind}/{tenant}/{actor}/{request}")


def key_id(control: PrivacyControl) -> str:
    return hashlib.sha256(bytes.fromhex(control.artifact_key.get_secret_value())).hexdigest()


def _guard(value: Any, head: JournalHead, instance: str) -> None:
    if (
        not value
        or tuple(value[:2]) != (head.seq, head.mac)
        or tuple(value[2:]) != ("synthetic", instance)
    ):
        raise PrivacyUnavailable()


HEAD_QUERY = "SELECT p.seq,p.mac,g.data_mode,g.instance_id FROM app.privacy_authority_head() p CROSS JOIN infra.environment_guard g WHERE g.singleton"


async def check_head(database: AsyncSession, head: JournalHead, instance: str) -> None:
    _guard((await database.execute(text(HEAD_QUERY))).one_or_none(), head, instance)


def assert_connection_authority(database: Connection, head: JournalHead, instance: str) -> None:
    _guard(database.execute(text(HEAD_QUERY)).one_or_none(), head, instance)


async def authority_ready(settings: Settings, sessions: async_sessionmaker[AsyncSession]) -> bool:
    if settings.privacy_control_file is None:
        return True  # Disabled feature is not a claim of restore suppression.
    try:
        control = control_for(settings)
        journal = SuppressionJournal(control)
        async with journal.async_lock(settings.readiness_timeout):
            _, head = journal.verified_locked()
            async with session_scope(sessions) as database:
                await check_head(database, head, control.instance_id)
        return True
    except Exception:
        return False


def assert_engine_authority(engine: Engine, path: Path) -> None:
    """Known workers use this before financial execution; pool connection closes."""
    try:
        control = load_control(path)
        journal = SuppressionJournal(control)
        with journal.lock():
            _, head = journal.verified_locked()
            with engine.connect() as database:
                _guard(database.execute(text(HEAD_QUERY)).one_or_none(), head, control.instance_id)
    except Exception:
        raise PrivacyUnavailable() from None


@asynccontextmanager
async def transaction(
    request: Request,
    principal: Principal,
    tenant: UUID,
) -> AsyncIterator[tuple["PrivacyLifecycle", VerifiedTenantTransaction]]:
    control = control_for(request.app.state.settings)
    journal = SuppressionJournal(control)
    # Global lock order: private journal -> existing browser session -> source roots.
    async with journal.async_lock(request.app.state.settings.readiness_timeout):
        _, head = journal.verified_locked()
        async with browser_tenant_transaction(request, principal, tenant) as context:
            await check_head(context.session, head, control.instance_id)
            yield PrivacyLifecycle(control, journal), context
        # Successful DB commit is inside the private authority critical section.


class PrivacyLifecycle:
    def __init__(self, control: PrivacyControl, journal: SuppressionJournal) -> None:
        self.control = control
        self.journal = journal

    async def authorize(
        self, context: VerifiedTenantTransaction, value: PrivacyAction
    ) -> dict[str, Any]:
        context.require_scope(context.scope)
        row = await context.session.scalar(
            text("SELECT app.privacy_authorize(:kind,CAST(:scope AS jsonb))"),
            {"kind": value.kind, "scope": json.dumps(value.scope.model_dump(mode="json"))},
        )
        if not isinstance(row, dict):
            raise PrivacyUnavailable()
        return row

    async def submit(
        self,
        context: VerifiedTenantTransaction,
        request: Request,
        principal: Principal,
        value: PrivacyAction,
    ) -> PrivacyJob:
        identity = operation_id(context.scope.tenant_id, principal.id, value.request_id)
        digest = privacy_stepup.action_digest(value)
        existing = await context.session.scalar(
            text("SELECT app.privacy_existing(:request,:digest)"),
            {"request": identity, "digest": digest},
        )
        if existing is not None:
            return PrivacyJob.model_validate(existing)
        authority = await self.authorize(context, value)
        await privacy_stepup.consume(request, principal, context.scope.tenant_id, value)
        entry = None
        if value.kind == "delete":
            entry = self.journal.append_locked(
                SuppressionIntent(
                    operation_id=identity,
                    tenant_id=context.scope.tenant_id,
                    actor_id=principal.id,
                    workspace_id=UUID(authority["workspace_id"]),
                    kind="delete",
                    consent_id=None,
                )
            )
        result = await context.session.scalar(
            text(
                "SELECT app.privacy_request(:kind,CAST(:scope AS jsonb),:request,:digest,:expires,:maximum,:key,:seq,:previous,:mac)"
            ),
            {
                "kind": value.kind,
                "scope": json.dumps(value.scope.model_dump(mode="json")),
                "request": identity,
                "digest": digest,
                "expires": int(time.time()) + self.control.artifact_seconds
                if value.kind == "export"
                else None,
                "maximum": self.control.max_artifact_bytes,
                "key": key_id(self.control),
                "seq": entry.seq if entry else None,
                "previous": entry.previous if entry else None,
                "mac": entry.mac if entry else None,
            },
        )
        return PrivacyJob.model_validate(result)

    async def revoke(self, context: VerifiedTenantTransaction, identity: UUID) -> None:
        context.require_scope(context.scope)
        workspace = await context.session.scalar(
            text(
                "SELECT workspace_id FROM app.consents WHERE tenant_id=:tenant AND id=:id AND grantor_user_id=:actor"
            ),
            {"tenant": context.scope.tenant_id, "id": identity, "actor": context.scope.user_id},
        )
        if not isinstance(workspace, UUID):
            raise HTTPException(404)
        target = operation_id(context.scope.tenant_id, context.scope.user_id, identity, "revoke")
        if any(entry.operation_id == target for entry in self.journal.verified_locked()[0]):
            return
        entry = self.journal.append_locked(
            SuppressionIntent(
                operation_id=target,
                tenant_id=context.scope.tenant_id,
                actor_id=context.scope.user_id,
                workspace_id=workspace,
                kind="revoke",
                consent_id=identity,
            )
        )
        await context.session.execute(
            text("SELECT app.privacy_record_revoke(:seq,:previous,:mac,:operation,:consent)"),
            {
                "seq": entry.seq,
                "previous": entry.previous,
                "mac": entry.mac,
                "operation": entry.operation_id,
                "consent": identity,
            },
        )

    async def revoke_projection(self, context: VerifiedTenantTransaction, identity: UUID) -> None:
        context.require_scope(context.scope)
        workspace = await context.session.scalar(
            text("SELECT app.privacy_projection_revoke_scope(:id)"), {"id": identity}
        )
        if not isinstance(workspace, UUID):
            raise HTTPException(404)
        target = operation_id(
            context.scope.tenant_id, context.scope.user_id, identity, "projection-revoke"
        )
        if any(entry.operation_id == target for entry in self.journal.verified_locked()[0]):
            return
        entry = self.journal.append_locked(
            SuppressionIntent(
                operation_id=target,
                tenant_id=context.scope.tenant_id,
                actor_id=context.scope.user_id,
                workspace_id=workspace,
                kind="projection_revoke",
                consent_id=None,
                projection_id=identity,
            )
        )
        await context.session.execute(
            text(
                "SELECT app.privacy_record_projection_revoke(:seq,:previous,:mac,:operation,:projection)"
            ),
            {
                "seq": entry.seq,
                "previous": entry.previous,
                "mac": entry.mac,
                "operation": entry.operation_id,
                "projection": identity,
            },
        )

    async def get(self, context: VerifiedTenantTransaction, identity: UUID) -> PrivacyJob:
        context.require_scope(context.scope)
        return PrivacyJob.model_validate(
            await context.session.scalar(text("SELECT app.privacy_get(:id)"), {"id": identity})
        )

    async def listing(
        self, context: VerifiedTenantTransaction, limit: int, offset: int
    ) -> PrivacyJobPage:
        context.require_scope(context.scope)
        rows = await context.session.scalar(
            text("SELECT app.privacy_list(:limit,:offset)"), {"limit": limit + 1, "offset": offset}
        )
        if not isinstance(rows, list):
            raise PrivacyUnavailable()
        return PrivacyJobPage(
            tenant_id=context.scope.tenant_id,
            items=[PrivacyJob.model_validate(row) for row in rows[:limit]],
            next_offset=offset + limit if len(rows) > limit and offset + limit <= 10000 else None,
        )

    async def download(self, context: VerifiedTenantTransaction, identity: UUID) -> bytes:
        context.require_scope(context.scope)
        row = await context.session.scalar(
            text("SELECT app.privacy_download(:id)"), {"id": identity}
        )
        if not isinstance(row, dict) or row.get("artifact_key_id") != key_id(self.control):
            raise PrivacyUnavailable()
        cipher = ArtifactCipher(
            self.control.artifact_key.get_secret_value(), self.control.chunk_bytes
        )
        parts = []
        total = 0
        for ordinal, chunk in enumerate(row["chunks"]):
            if chunk["ordinal"] != ordinal:
                raise PrivacyUnavailable()
            data = cipher.open(
                base64.b64decode(chunk["sealed"].replace("\n", ""), validate=True),
                context_for(row, ordinal),
                now=int(time.time()),
            )
            total += len(data)
            if total > self.control.max_artifact_bytes:
                raise PrivacyUnavailable()
            parts.append(data)
        if total != row["plain_bytes"]:
            raise PrivacyUnavailable()
        return b"".join(parts)


def replay_authority(engine: Engine, control: PrivacyControl) -> int:
    """Explicit operator recovery; never called by app routes or a worker role."""
    journal = SuppressionJournal(control)
    with journal.lock():
        rows, head = journal.verified_locked()
        with engine.begin() as database:
            role = database.scalar(text("SELECT session_user"))
            guard = database.execute(
                text("SELECT data_mode,instance_id FROM infra.environment_guard WHERE singleton")
            ).one()
            if role not in {"fincopilot_migrator", "fincopilot_admin", "postgres"} or tuple(
                guard
            ) != ("synthetic", control.instance_id):
                raise PrivacyUnavailable()
            current = database.execute(
                text("SELECT seq,mac FROM app.privacy_authority_head()")
            ).one()
            if current.seq > head.seq or (current.seq == head.seq and current.mac != head.mac):
                raise PrivacyUnavailable()
            # Staff authority is intentionally not recovered as usable consent.
            # Every protected restore/recovery runs this while still offline,
            # even when the external privacy head already matches the snapshot.
            # Fresh customer decisions/source rights/delegations are required.
            database.execute(text("SELECT app.staff_restore_quarantine()"))
            database.execute(text("SELECT app.analytics_restore_quarantine()"))
            # Administrative capabilities are not restored as current authority.
            # Explicit protected manual re-enrollment is required after recovery.
            database.execute(text("SELECT app.platform_management_restore_quarantine()"))
            # Pending admission is equally unable to prove current authority
            # after restoring its own revoked-state rows. Keep completed local
            # receipts, but require fresh invitations/approval after recovery.
            database.execute(text("SELECT app.customer_enrollment_restore_quarantine()"))
            for entry in rows:
                if entry.seq <= current.seq:
                    continue
                database.execute(
                    text(
                        "SELECT app.privacy_replay_intent(:seq,:previous,:mac,:operation,:tenant,:actor,:workspace,:kind,:consent,:projection)"
                    ),
                    {
                        "seq": entry.seq,
                        "previous": entry.previous,
                        "mac": entry.mac,
                        "operation": entry.operation_id,
                        "tenant": entry.tenant_id,
                        "actor": entry.actor_id,
                        "workspace": entry.workspace_id,
                        "kind": entry.kind,
                        "consent": entry.consent_id,
                        "projection": entry.projection_id,
                    },
                )
            _guard(database.execute(text(HEAD_QUERY)).one(), head, control.instance_id)
        return head.seq


async def contextual_revoke(
    context: VerifiedTenantTransaction, identity: UUID, *, projection: bool = False
) -> bool:
    """Existing internal services journal when their trusted context enables it."""
    info = getattr(context.session, "info", {})
    if "privacy_control_file" in info:
        path = info["privacy_control_file"]
    else:
        path = os.environ.get("FINCOPILOT_PRIVACY_CONTROL_FILE")
    if path is None:
        return False
    control = load_control(Path(path))
    journal = SuppressionJournal(control)
    async with journal.async_lock():
        _, head = journal.verified_locked()
        await check_head(context.session, head, control.instance_id)
        service = PrivacyLifecycle(control, journal)
        if projection:
            await service.revoke_projection(context, identity)
        else:
            await service.revoke(context, identity)
    # Caller still owns its outer transaction. Admission fails closed in the
    # brief write-ahead/commit gap; rollback retains its intent for replay.
    return True
