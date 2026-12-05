"""Owner workspace service and bounded public contracts."""

import unicodedata
from typing import Annotated, Any, Literal, Self
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import Field, field_validator, model_validator
from sqlalchemy import RowMapping, text

from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import authorize_workspace

WorkspaceType = Literal["personal", "household", "business"]
EntityType = Literal["unknown", "sole_proprietorship", "llc", "corporation", "partnership", "other"]
Name = Annotated[str, Field(min_length=1, max_length=100)]


def clean_name(value: str | None) -> str | None:
    if value is None:
        return None
    if not value.strip() or any(unicodedata.category(char).startswith("C") for char in value):
        raise ValueError("Name requires printable text")
    return value.strip()


class BusinessInput(ApiModel):
    legal_name: Name | None = None
    entity_type: EntityType = "unknown"
    _name = field_validator("legal_name")(clean_name)


class BusinessPatch(ApiModel):
    legal_name: Name | None = None
    entity_type: EntityType | None = None
    _name = field_validator("legal_name")(clean_name)

    @model_validator(mode="after")
    def explicit_fields(self) -> Self:
        if not self.model_fields_set or (
            "entity_type" in self.model_fields_set and self.entity_type is None
        ):
            raise ValueError("Supply valid business changes")
        return self


class WorkspaceCreate(ApiModel):
    name: Name
    type: WorkspaceType
    business: BusinessInput | None = None
    _name = field_validator("name")(clean_name)

    @model_validator(mode="after")
    def business_only(self) -> Self:
        if self.type != "business" and self.business is not None:
            raise ValueError("Business metadata requires a business workspace")
        return self


class WorkspaceCreatePair(ApiModel):
    personal: WorkspaceCreate
    business: WorkspaceCreate

    @model_validator(mode="after")
    def types_match(self) -> Self:
        if self.personal.type != "personal" or self.business.type != "business":
            raise ValueError("Pair requires Personal and Business workspaces")
        return self


class WorkspacePatch(ApiModel):
    version: int = Field(ge=1, le=2147483646, strict=True)
    name: Name | None = None
    business: BusinessPatch | None = None
    _name = field_validator("name")(clean_name)

    @model_validator(mode="after")
    def changes(self) -> Self:
        if not self.model_fields_set - {"version"}:
            raise ValueError("Supply settings changes")
        if any(
            field in self.model_fields_set and getattr(self, field) is None
            for field in ("name", "business")
        ):
            raise ValueError("Settings cannot be null")
        return self


class BusinessEntity(BusinessInput):
    id: UUID
    verification_status: Literal["unverified"] = "unverified"


class Workspace(ApiModel):
    tenant_id: UUID
    id: UUID
    name: str
    type: WorkspaceType
    role: Literal["Owner"]
    version: int
    created_at: UtcDatetime
    business: BusinessEntity | None = None


class WorkspaceList(ApiModel):
    items: list[Workspace]
    limit: int
    offset: int
    has_more: bool


class ScopeResponse(ApiModel):
    tenant_id: UUID
    mode: Literal["workspace", "unified"]
    workspace_ids: tuple[UUID, ...]


SELECT_WORKSPACE = (
    "SELECT w.tenant_id,w.id,w.name,w.type::text,w.version,w.created_at,m.role::text,"
    "b.id AS entity_id,b.legal_name,b.entity_type "
    "FROM app.workspaces w JOIN app.memberships m ON (m.tenant_id,m.workspace_id)=(w.tenant_id,w.id) "
    "LEFT JOIN app.business_entities b ON (b.tenant_id,b.workspace_id)=(w.tenant_id,w.id) "
    "WHERE w.tenant_id=:tenant AND w.owner_user_id=:user AND m.user_id=:user AND m.role='Owner' "
)


def serialize(row: RowMapping) -> Workspace:
    business = None
    if row["type"] == "business":
        if row["entity_id"] is None:
            raise HTTPException(503)
        business = BusinessEntity(
            id=row["entity_id"], legal_name=row["legal_name"], entity_type=row["entity_type"]
        )
    return Workspace(
        tenant_id=row["tenant_id"],
        id=row["id"],
        name=row["name"],
        type=row["type"],
        role=row["role"],
        version=row["version"],
        created_at=row["created_at"],
        business=business,
    )


async def get_workspace(context: VerifiedTenantTransaction, workspace_id: UUID) -> Workspace:
    await authorize_workspace(context, workspace_id, "read_metadata")
    row = (
        (
            await context.session.execute(
                text(SELECT_WORKSPACE + "AND w.id=:id"),
                {
                    "tenant": context.scope.tenant_id,
                    "user": context.scope.user_id,
                    "id": workspace_id,
                },
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise HTTPException(404)
    return serialize(row)


async def list_workspaces(
    context: VerifiedTenantTransaction, limit: int, offset: int
) -> WorkspaceList:
    context.require_scope(context.scope)
    if (
        type(limit) is not int
        or type(offset) is not int
        or not 1 <= limit <= 100
        or not 0 <= offset <= 10000
    ):
        raise HTTPException(400)
    rows = (
        (
            await context.session.execute(
                text(SELECT_WORKSPACE + "ORDER BY w.created_at,w.id LIMIT :limit OFFSET :offset"),
                {
                    "tenant": context.scope.tenant_id,
                    "user": context.scope.user_id,
                    "limit": limit + 1,
                    "offset": offset,
                },
            )
        )
        .mappings()
        .all()
    )
    return WorkspaceList(
        items=[serialize(row) for row in rows[:limit]],
        limit=limit,
        offset=offset,
        has_more=len(rows) > limit,
    )


async def create_workspace(context: VerifiedTenantTransaction, value: WorkspaceCreate) -> Workspace:
    context.require_scope(context.scope)
    workspace_id = uuid4()
    await context.session.execute(
        text(
            "INSERT INTO app.workspaces(tenant_id,id,owner_user_id,type,name) VALUES (:tenant,:id,:user,CAST(:type AS app.workspace_type),:name)"
        ),
        {
            "tenant": context.scope.tenant_id,
            "id": workspace_id,
            "user": context.scope.user_id,
            "type": value.type,
            "name": value.name,
        },
    )
    await context.session.execute(
        text(
            "INSERT INTO app.memberships(tenant_id,id,workspace_id,user_id,role) VALUES (:tenant,:id,:workspace,:user,'Owner')"
        ),
        {
            "tenant": context.scope.tenant_id,
            "id": uuid4(),
            "workspace": workspace_id,
            "user": context.scope.user_id,
        },
    )
    if value.type == "business":
        business = value.business or BusinessInput()
        await context.session.execute(
            text(
                "INSERT INTO app.business_entities(tenant_id,id,workspace_id,legal_name,entity_type) VALUES (:tenant,:id,:workspace,:name,:type)"
            ),
            {
                "tenant": context.scope.tenant_id,
                "id": uuid4(),
                "workspace": workspace_id,
                "name": business.legal_name,
                "type": business.entity_type,
            },
        )
    return await get_workspace(context, workspace_id)


async def patch_workspace(
    context: VerifiedTenantTransaction, workspace_id: UUID, value: WorkspacePatch
) -> Workspace:
    await authorize_workspace(context, workspace_id, "manage_settings")
    before = await get_workspace(context, workspace_id)
    if value.business is not None and before.type != "business":
        raise HTTPException(422)
    updated = (
        await context.session.execute(
            text(
                "UPDATE app.workspaces SET name=COALESCE(:name,name),version=version+1,updated_at=CURRENT_TIMESTAMP "
                "WHERE tenant_id=:tenant AND id=:id AND owner_user_id=:user AND version=:version RETURNING id"
            ),
            {
                "tenant": context.scope.tenant_id,
                "name": value.name,
                "id": workspace_id,
                "user": context.scope.user_id,
                "version": value.version,
            },
        )
    ).scalar_one_or_none()
    if updated is None:
        raise HTTPException(409)
    if value.business is not None:
        changes: dict[str, Any] = value.business.model_dump(exclude_unset=True)
        # Keys come exclusively from the fixed typed model, never arbitrary JSON.
        assignments = ",".join(key + "=:" + key for key in changes)
        await context.session.execute(
            text(
                "UPDATE app.business_entities SET "
                + assignments
                + " WHERE tenant_id=:tenant AND workspace_id=:workspace"
            ),
            {**changes, "tenant": context.scope.tenant_id, "workspace": workspace_id},
        )
    return await get_workspace(context, workspace_id)
