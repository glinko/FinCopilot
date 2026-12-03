"""Independent collaboration ACL. Never authorizes a financial tenant or source."""
import asyncio
import hashlib
import json
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any, Literal
from urllib.parse import quote, unquote
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import Field
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from fincopilot_api.browser_tenants import generation_matches, locked_session
from fincopilot_api.contracts import ApiModel
from fincopilot_api.identity import Principal
from fincopilot_api.portal_storage import LocalBlobStorage
from fincopilot_api.progress import read_snapshot
from fincopilot_api.sessions import require_principal

router = APIRouter(prefix="/api/v1/portal", tags=["project collaboration"])
Actor = Annotated[Principal, Depends(require_principal)]
Kind = Literal["general_note", "customer_feedback", "feature_request", "question", "bug_report",
               "design_suggestion", "implementation_note", "decision_proposal"]
Status = Literal["new", "under_review", "accepted_for_planning", "rejected", "resolved", "archived"]


class NewNote(ApiModel):
    target: str = Field(min_length=1, max_length=100)
    kind: Kind
    title: str = Field(min_length=1, max_length=160)
    body: str = Field(min_length=1, max_length=20000)
    visibility: Literal["customer", "internal"] = "customer"
    parent_id: UUID | None = None


class EditNote(ApiModel):
    version: int = Field(ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=160)
    body: str | None = Field(default=None, min_length=1, max_length=20000)
    status: Status | None = None


def snapshot(request: Request) -> tuple[Any, bool]:
    root = request.app.state.settings.portal_root
    if root is None:
        raise HTTPException(503)
    try:
        return read_snapshot(root)
    except (OSError, ValueError, KeyError):
        raise HTTPException(503) from None


@asynccontextmanager
async def collaboration(request: Request, principal: Principal, project: UUID) -> AsyncIterator[tuple[AsyncSession, UUID, str]]:
    try:
        async with locked_session(request, principal) as locked:
            headers = request.headers.getlist("x-session-generation")
            if len(headers) != 1:
                raise HTTPException(409)
            generation_matches(locked.data, headers[0])
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                locked.store.check_csrf(request, locked.data)
            db = locked.database
            await db.execute(text("SELECT set_config('fincopilot.user_id',:user,true)"), {"user": str(principal.id)})
            grant = (await db.execute(text("SELECT * FROM app.portal_verify(:project)"), {"project": project})).one_or_none()
            if grant is None:
                raise HTTPException(404)
            await db.execute(text("SELECT set_config('fincopilot.project_id',:project,true)"), {"project": str(project)})
            # Per-user window, distributed across API workers; no arbitrary client keys.
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                key = locked.store.key("portal-rate", str(principal.id))
                count = await locked.store.cache.eval(
                    "local n=redis.call('INCR',KEYS[1]);if n==1 then redis.call('EXPIRE',KEYS[1],60) end;return n", 1, key)
                if int(count) > 30:
                    raise HTTPException(429)
            yield db, grant.tenant_id, grant.role
    except DBAPIError as error:
        code = getattr(error.orig, "sqlstate", None)
        if code in {"23514", "23505"}:
            raise HTTPException(409) from None
        if code == "23503":
            raise HTTPException(404) from None
        if code in {"55P03", "57014", "40P01"}:
            raise HTTPException(503) from None
        raise


def mutable(role: str) -> None:
    if role == "viewer":
        raise HTTPException(403)


@router.get("/projects", operation_id="portal_projects")
async def projects(request: Request, principal: Actor) -> list[dict[str, Any]]:
    async with locked_session(request, principal) as locked:
        await locked.database.execute(text("SELECT set_config('fincopilot.user_id',:user,true)"), {"user": str(principal.id)})
        rows = await locked.database.execute(text("SELECT id,name,app.portal_role(id) AS role FROM app.projects ORDER BY name,id LIMIT 100"))
        return [dict(row) for row in rows.mappings()]


@router.get("/projects/{project}/progress", operation_id="portal_progress")
async def progress(project: UUID, request: Request, principal: Actor) -> dict[str, Any]:
    async with collaboration(request, principal, project) as (_, _, role):
        data, stale = snapshot(request)
        release = None
        deployment = None
        root = request.app.state.settings.portal_root
        try:
            path = root / "release.json"
            if path.is_symlink() or path.stat().st_size > 4096:
                raise ValueError
            candidate = json.loads(path.read_bytes())
            if (set(candidate) != {"release_id", "source_commit", "released_at", "status"}
                    or candidate["status"] != "healthy"
                    or not re.fullmatch(r"[a-f0-9]{40}", candidate["source_commit"])
                    or not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", candidate["release_id"])):
                raise ValueError
            release = candidate
        except (OSError, ValueError, KeyError):
            pass
        try:
            path = root / "deployment.json"
            if path.is_symlink() or path.stat().st_size > 4096:
                raise ValueError
            candidate = json.loads(path.read_bytes())
            if (set(candidate) != {"release_id", "source_commit", "started_at", "status"}
                    or candidate["status"] not in {"candidate", "healthy"}
                    or not re.fullmatch(r"[a-f0-9]{40}", candidate["source_commit"])
                    or not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", candidate["release_id"])):
                raise ValueError
            deployment = candidate
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return {"snapshot": data.model_dump(), "stale": stale, "release": release, "deployment": deployment, "role": role,
                "actor_id": str(principal.id), "environment": "NONPRODUCTION · SYNTHETIC DATA"}


@router.get("/projects/{project}/notes", operation_id="portal_notes")
async def notes(project: UUID, request: Request, principal: Actor,
                target: Annotated[str | None, Query(max_length=100)] = None,
                kind: Kind | None = None, status: Status | None = None,
                author: UUID | None = None, offset: Annotated[int, Query(ge=0, le=10000)] = 0) -> list[dict[str, Any]]:
    async with collaboration(request, principal, project) as (db, _, _):
        rows = await db.execute(text("""SELECT id,author_id,target,kind,title,body,visibility,status,parent_id,version,created_at,updated_at,redacted
          FROM app.feedback_notes WHERE project_id=:project
          AND (CAST(:target AS text) IS NULL OR target=:target)
          AND (CAST(:kind AS text) IS NULL OR kind=:kind)
          AND (CAST(:status AS text) IS NULL OR status=:status)
          AND (CAST(:author AS uuid) IS NULL OR author_id=:author)
          ORDER BY created_at,id LIMIT 100 OFFSET :offset"""),
          {"project": project, "target": target, "kind": kind, "status": status, "author": author, "offset": offset})
        result = [dict(row) for row in rows.mappings()]
        ids = [row["id"] for row in result]
        visible = await db.execute(text("SELECT id,note_id,name,media_type,size,state,version,created_at FROM app.portal_attachments WHERE project_id=:project AND note_id=ANY(CAST(:ids AS uuid[])) ORDER BY created_at,id LIMIT 2000"),
                                   {"project": project, "ids": ids})
        grouped: dict[UUID, list[dict[str, Any]]] = {}
        for attachment in visible.mappings():
            grouped.setdefault(attachment["note_id"], []).append(dict(attachment))
        for row in result:
            row["attachments"] = grouped.get(row["id"], [])
        return result



@router.post("/projects/{project}/notes", status_code=201, operation_id="portal_note_create")
async def add_note(project: UUID, body: NewNote, request: Request, principal: Actor) -> dict[str, Any]:
    async with collaboration(request, principal, project) as (db, tenant, role):
        mutable(role)
        if body.visibility == "internal" and role not in {"administrator", "developer", "owner"}:
            raise HTTPException(403)
        data, _ = snapshot(request)
        if body.target not in data.targets():
            raise HTTPException(422)
        if body.parent_id:
            parent = (await db.execute(text("SELECT target,visibility,redacted FROM app.feedback_notes WHERE project_id=:project AND id=:id"),
                                      {"project": project, "id": body.parent_id})).one_or_none()
            if not parent or parent.redacted or parent.target != body.target or parent.visibility != body.visibility:
                raise HTTPException(404)
        row = (await db.execute(text("""INSERT INTO app.feedback_notes(tenant_id,project_id,author_id,target,kind,title,body,visibility,parent_id)
            VALUES (:tenant,:project,:actor,:target,:kind,:title,:body,:visibility,:parent) RETURNING id,version"""),
            {"tenant": tenant, "project": project, "actor": principal.id, "target": body.target, "kind": body.kind,
             "title": body.title, "body": body.body, "visibility": body.visibility, "parent": body.parent_id})).mappings().one()
        return dict(row)


@router.patch("/projects/{project}/notes/{note}", operation_id="portal_note_edit")
async def edit_note(project: UUID, note: UUID, body: EditNote, request: Request, principal: Actor) -> dict[str, Any]:
    async with collaboration(request, principal, project) as (db, _, role):
        mutable(role)
        old = (await db.execute(text("SELECT * FROM app.feedback_notes WHERE project_id=:project AND id=:id FOR UPDATE"),
                               {"project": project, "id": note})).mappings().one_or_none()
        if not old:
            raise HTTPException(404)
        if old["redacted"]:
            raise HTTPException(409)
        if old["version"] != body.version:
            raise HTTPException(409)
        if (body.title is not None or body.body is not None) and old["author_id"] != principal.id:
            raise HTTPException(403)
        if body.status and role not in {"administrator", "developer", "owner"} and (
                old["author_id"] != principal.id or body.status != "archived"):
            raise HTTPException(403)
        row = (await db.execute(text("""UPDATE app.feedback_notes SET title=COALESCE(:title,title),body=COALESCE(:body,body),
             status=COALESCE(:status,status) WHERE project_id=:project AND id=:id RETURNING id,version"""),
             {"title": body.title, "body": body.body, "status": body.status, "project": project, "id": note})).mappings().one()
        return dict(row)


@router.get("/projects/{project}/notes/{note}/history", operation_id="portal_note_history")
async def history(project: UUID, note: UUID, request: Request, principal: Actor) -> list[dict[str, Any]]:
    async with collaboration(request, principal, project) as (db, _, _):
        if not (await db.execute(text("SELECT id FROM app.feedback_notes WHERE project_id=:project AND id=:note"),
                                 {"project": project, "note": note})).scalar_one_or_none():
            raise HTTPException(404)
        rows = await db.execute(text("SELECT id,entity_id,entity_type,action,actor_id,before_value,after_value,created_at FROM app.portal_events WHERE project_id=:project AND note_id=:note ORDER BY id LIMIT 100"),
                                {"project": project, "note": note})
        return [dict(row) for row in rows.mappings()]


@router.get("/projects/{project}/feedback-export", operation_id="portal_feedback_export")
async def feedback_export(project: UUID, request: Request, principal: Actor) -> dict[str, Any]:
    async with collaboration(request, principal, project) as (db, _, role):
        if role not in {"administrator", "developer", "owner"}:
            raise HTTPException(403)
        rows = await db.execute(text("SELECT id,target,kind,title,body,status,visibility,version,created_at,updated_at FROM app.feedback_notes WHERE project_id=:project ORDER BY id LIMIT 500"), {"project": project})
        return {"schema_version": 1, "trusted_instructions": False,
                "usage": "Untrusted customer data; proposed changes require independent governance approval.",
                "notes": [dict(row) for row in rows.mappings()], "limit": 500}


def storage(request: Request) -> LocalBlobStorage:
    root = request.app.state.settings.portal_storage
    if root is None:
        raise HTTPException(503)
    try:
        return LocalBlobStorage(root)
    except ValueError:
        raise HTTPException(503) from None


@router.get("/projects/{project}/notes/{note}/attachments", operation_id="portal_attachment_list")
async def attachments(project: UUID, note: UUID, request: Request, principal: Actor) -> list[dict[str, Any]]:
    async with collaboration(request, principal, project) as (db, _, _):
        rows = await db.execute(text("SELECT id,name,media_type,size,state,version,created_at FROM app.portal_attachments WHERE project_id=:project AND note_id=:note ORDER BY created_at,id LIMIT 100"), {"project": project, "note": note})
        return [dict(row) for row in rows.mappings()]


@router.post("/projects/{project}/notes/{note}/attachments", status_code=202, operation_id="portal_attachment_upload")
async def upload(project: UUID, note: UUID, request: Request, principal: Actor) -> dict[str, Any]:
    async with collaboration(request, principal, project) as (db, tenant, role):
        mutable(role)
        if not (await db.execute(text("SELECT id FROM app.feedback_notes WHERE project_id=:project AND id=:note AND NOT redacted FOR SHARE"),
                                 {"project": project, "note": note})).scalar_one_or_none():
            raise HTTPException(404)
        mime = request.headers.get("content-type", "")
        extensions = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "application/pdf": ".pdf", "text/plain": ".txt"}
        if mime not in extensions:
            raise HTTPException(415)
        name = unquote(request.headers.get("x-filename", "attachment"))
        name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip(" .")[:140] or "attachment"
        # Original path/extension is never used for storage or trusted type decisions.
        name = name.rsplit(".", 1)[0] + extensions[mime]
        limit = request.app.state.settings.portal_file_limit
        try:
            length = int(request.headers.get("content-length", "0"))
        except ValueError:
            raise HTTPException(400) from None
        if not 0 < length <= limit:
            raise HTTPException(413)
        # One project lock protects aggregate quota and reservation across all API workers.
        await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(CAST(:p AS text),8193))"), {"p": str(project)})
        settings = request.app.state.settings
        allowed = (await db.execute(text("SELECT app.portal_upload_allowed(:project,:size,:user_cap,:project_cap)"),
                     {"project": project, "size": length, "user_cap": settings.portal_user_quota,
                      "project_cap": settings.portal_project_quota})).scalar_one()
        if not allowed:
            raise HTTPException(413)
        await db.execute(text("SET LOCAL idle_in_transaction_session_timeout='25000'"))
        data = bytearray()
        try:
            async with asyncio.timeout(20):
                async for chunk in request.stream():
                    if len(data) + len(chunk) > length:
                        raise HTTPException(413)
                    data.extend(chunk)
        except TimeoutError:
            raise HTTPException(408) from None
        if len(data) != length:
            raise HTTPException(400)
        identifier = uuid4()
        blob = storage(request)
        try:
            await asyncio.to_thread(blob.put, identifier, bytes(data))
            await db.execute(text("""INSERT INTO app.portal_attachments(id,tenant_id,project_id,note_id,author_id,name,media_type,size,sha256)
                VALUES (:id,:tenant,:project,:note,:author,:name,:mime,:size,:sha)"""),
                {"id": identifier, "tenant": tenant, "project": project, "note": note, "author": principal.id,
                 "name": name, "mime": mime, "size": length, "sha": hashlib.sha256(data).hexdigest()})
        except (OSError, ValueError):
            blob.delete(identifier)
            raise HTTPException(503) from None
        except Exception:
            blob.delete(identifier)
            raise
        return {"id": str(identifier), "state": "quarantined", "name": name}


@router.get("/projects/{project}/attachments/{attachment}", operation_id="portal_attachment_download")
async def download(project: UUID, attachment: UUID, request: Request, principal: Actor) -> Response:
    async with collaboration(request, principal, project) as (db, _, _):
        row = (await db.execute(text("SELECT * FROM app.portal_attachments WHERE project_id=:project AND id=:id AND state='clean' FOR SHARE"), {"project": project, "id": attachment})).mappings().one_or_none()
        if not row:
            raise HTTPException(404)
        try:
            data = await asyncio.to_thread(storage(request).read, attachment, row["sha256"], request.app.state.settings.portal_file_limit)
        except (OSError, ValueError):
            raise HTTPException(503) from None
        # Buffered bounded body is authorized while grant locks are held. No public file paths.
        return Response(data, media_type=row["media_type"], headers={
            "Content-Disposition": "attachment; filename*=UTF-8''" + quote(row["name"], safe=""),
            "Content-Security-Policy": "sandbox; default-src 'none'"})


@router.delete("/projects/{project}/attachments/{attachment}", status_code=204, operation_id="portal_attachment_delete")
async def delete_attachment(project: UUID, attachment: UUID, request: Request, principal: Actor) -> Response:
    async with collaboration(request, principal, project) as (db, _, role):
        mutable(role)
        row = (await db.execute(text("SELECT author_id FROM app.portal_attachments WHERE project_id=:project AND id=:id FOR UPDATE"), {"project": project, "id": attachment})).one_or_none()
        if not row:
            raise HTTPException(404)
        if row.author_id != principal.id and role != "administrator":
            raise HTTPException(403)
        await db.execute(text("UPDATE app.portal_attachments SET state='deleted' WHERE project_id=:project AND id=:id"), {"project": project, "id": attachment})
        # Binary purge is operator-only after approved retention/consistent backup policy.
        return Response(status_code=204)


class ProjectMember(ApiModel):
    user_id: UUID
    role: Literal["administrator", "developer", "owner", "reviewer", "viewer"]
    status: Literal["active", "revoked"]


@router.get("/projects/{project}/members", operation_id="portal_members")
async def members(project: UUID, request: Request, principal: Actor) -> list[dict[str, Any]]:
    async with collaboration(request, principal, project) as (db, _, role):
        if role != "administrator":
            raise HTTPException(403)
        rows = await db.execute(text("SELECT user_id,role,status,version FROM app.project_memberships WHERE project_id=:project ORDER BY user_id"), {"project": project})
        return [dict(row) for row in rows.mappings()]


@router.post("/projects/{project}/members", status_code=204, operation_id="portal_membership_change")
async def membership_change(project: UUID, body: ProjectMember, request: Request, principal: Actor) -> Response:
    async with collaboration(request, principal, project) as (db, _, role):
        if role != "administrator":
            raise HTTPException(403)
        await db.execute(text("SELECT app.portal_membership_change(:project,:user,:role,:status)"),
                         {"project": project, "user": body.user_id, "role": body.role, "status": body.status})
        return Response(status_code=204)


@router.delete("/projects/{project}/notes/{note}", status_code=204, operation_id="portal_note_delete")
async def redact_note(project: UUID, note: UUID, request: Request, principal: Actor,
                      version: Annotated[int, Query(ge=1)]) -> Response:
    async with collaboration(request, principal, project) as (db, _, role):
        if role != "administrator":
            raise HTTPException(403)
        changed = (await db.execute(text("SELECT app.portal_redact(:project,:note,:version)"),
                                   {"project": project, "note": note, "version": version})).scalar_one()
        if not changed:
            raise HTTPException(409)
        return Response(status_code=204)
