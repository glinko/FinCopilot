"""Current-authority internal analytics inputs; references never grant access."""

import hashlib
import hmac
import json
import re
from dataclasses import asdict, dataclass
from datetime import date
from typing import Any, Literal, cast
from uuid import UUID

from fastapi import HTTPException
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.money import Money
from pydantic import ConfigDict, Field, StrictBool, field_validator, model_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api import finance, financial_history
from fincopilot_api.analytics_read_context import (
    AnalyticsReadContext,
    reader_execute,
    reader_scalar,
    require_reader,
    service_reader,
)
from fincopilot_api.contracts import ApiModel
from fincopilot_api.tenancy import TenantAccessDenied, TenantScope, VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import WorkspaceScope, resolve_read_scope


class Frozen(ApiModel):
    model_config = ConfigDict(frozen=True)


def date_only_value(value: object) -> object:
    if type(value) is not date and (
        type(value) is not str or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) is None
    ):
        raise ValueError("Explicit date-only analytics bounds required")
    return value


class AnalyticsQuery(Frozen):
    view: Literal["personal", "household", "business", "unified"]
    workspace_ids: tuple[UUID, ...] = Field(min_length=1, max_length=100)
    account_ids: tuple[UUID, ...] | None = Field(default=None, min_length=1, max_length=100)
    start: date
    end_exclusive: date
    basis: Literal["account_activity", "economic_purpose", "cash_movement"] = "account_activity"
    currency: Literal["USD", "EUR"] | None = None
    include_pending: StrictBool = False

    @field_validator("start", "end_exclusive", mode="before")
    @classmethod
    def date_only(cls, value: Any) -> Any:
        return date_only_value(value)

    @field_validator("workspace_ids", "account_ids")
    @classmethod
    def unique_ids(cls, value: tuple[UUID, ...] | None) -> tuple[UUID, ...] | None:
        return None if value is None else tuple(sorted(set(value)))

    @model_validator(mode="after")
    def bounded(self) -> "AnalyticsQuery":
        if not 0 < (self.end_exclusive - self.start).days <= 3660:
            raise ValueError("Invalid analytics period")
        if self.view != "unified" and len(self.workspace_ids) != 1:
            raise ValueError("Select one context workspace")
        return self


class RecipientQuery(Frozen):
    business_id: UUID
    projection_ids: tuple[UUID, ...] = Field(min_length=1, max_length=100)

    @field_validator("projection_ids")
    @classmethod
    def unique_ids(cls, value: tuple[UUID, ...]) -> tuple[UUID, ...]:
        return tuple(sorted(set(value)))


class EvidenceRef(Frozen):
    kind: Literal["owner", "recipient"]
    object_id: UUID
    scope_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    revision: str = Field(pattern=r"^[a-f0-9]{64}$")


@dataclass(frozen=True)
class OwnerSelection:
    query: AnalyticsQuery
    tenant: TenantScope
    account_ids: tuple[UUID, ...]
    scope_key: str
    authority_revision: str


@dataclass(frozen=True)
class OwnerWindow:
    items: tuple[financial_history.FinancialRecord, ...]
    evidence: tuple[EvidenceRef, ...]
    scope_key: str
    revision: str
    cache_key: str
    cursor: UUID | None
    limit: int
    next_cursor: UUID | None
    coverage: Literal["bounded_local_window"] = "bounded_local_window"


@dataclass(frozen=True)
class RecipientSelection:
    query: RecipientQuery
    tenant: TenantScope
    scope_key: str
    authority_revision: str


@dataclass(frozen=True)
class RecipientSummary:
    data: dict[str, Any]
    evidence: tuple[EvidenceRef, ...]
    scope_key: str
    cache_key: str


def digest(*parts: object) -> str:
    encoded = json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


async def require_dashboard(context: VerifiedTenantTransaction) -> None:
    """A tenant switch may narrow dashboard access, never authorize a source."""
    if await context.session.scalar(text("SELECT app.tenant_dashboard_enabled()")) is not True:
        raise FinancialAccessDenied()


def require(context: VerifiedTenantTransaction, tenant: TenantScope | None = None) -> None:
    try:
        context.require_scope(tenant or context.scope)
    except TenantAccessDenied:
        raise FinancialAccessDenied("Analytics access denied") from None


async def scalar(context: VerifiedTenantTransaction, query: str, values: dict[str, object]) -> Any:
    require(context)
    try:
        async with context.session.begin_nested():
            return await context.session.scalar(text(query), values)
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if state == "42501":
            raise FinancialAccessDenied("Analytics access denied") from None
        if state in {"40001", "23505", "40P01", "55P03", "57014"}:
            raise FinancialConflict("Analytics state unavailable") from None
        if state in {"23514", "23502", "22P02", "22003"}:
            raise FinancialValidation("Invalid analytics input") from None
        raise


async def select_owner(context: AnalyticsReadContext, query: AnalyticsQuery) -> OwnerSelection:
    require_reader(context)
    query = AnalyticsQuery.model_validate(query.model_dump())
    if service_reader(context):
        await reader_scalar(
            context,
            "SELECT worker.analytics_job_validate_query(CAST(:query AS jsonb))",
            {"query": query.model_dump_json()},
        )
    try:
        scope = await resolve_read_scope(context, "unified", list(query.workspace_ids))
    except HTTPException:
        raise FinancialAccessDenied("Analytics access denied") from None
    proof = await reader_scalar(
        context,
        "SELECT app.analytics_owner_authority(CAST(:ids AS uuid[]))",
        {"ids": list(scope.workspace_ids)},
    )
    if not isinstance(proof, str) or not re.fullmatch(r"[a-f0-9]{64}", proof):
        raise FinancialValidation("Invalid authority proof")
    kinds: dict[UUID, str] = dict(
        cast(
            list[tuple[UUID, str]],
            (
                await reader_execute(
                    context,
                    "workspace_kinds",
                    text(
                        "SELECT id,type::text FROM app.workspaces WHERE tenant_id=:tenant AND id=ANY(CAST(:ids AS uuid[]))"
                    ),
                    {"tenant": context.scope.tenant_id, "ids": list(scope.workspace_ids)},
                )
            ).all(),
        )
    )
    if query.view != "unified" and any(
        kinds.get(identity) != query.view for identity in scope.workspace_ids
    ):
        raise FinancialAccessDenied("Analytics context denied")
    if query.account_ids is not None:
        accounts = []
        for identity in query.account_ids:
            account = await finance.get_account(context, scope, identity)
            current = await reader_scalar(
                context,
                "SELECT app.reconciliation_current(:tenant,:id,'account')",
                {"tenant": context.scope.tenant_id, "id": identity},
            )
            if current is not True:
                raise FinancialConflict("Current account selection unavailable")
            accounts.append(account)
    else:
        rows = (
            (
                await reader_execute(
                    context,
                    "accounts",
                    text(
                        "SELECT * FROM app.accounts WHERE tenant_id=:tenant AND source_workspace_id=ANY(CAST(:ids AS uuid[])) "
                        "AND id NOT IN (SELECT app.reconciliation_excluded(:tenant,CAST(:ids AS uuid[]),'account')) "
                        "ORDER BY id LIMIT 101"
                    ),
                    {"tenant": context.scope.tenant_id, "ids": list(scope.workspace_ids)},
                )
            )
            .mappings()
            .all()
        )
        if len(rows) > 100:
            raise FinancialValidation("Select a bounded account inventory")
        accounts = [finance.account_entity(row) for row in rows]
    identities = tuple(sorted(account.id for account in accounts))
    key = digest(
        "owner-scope-v1",
        asdict(context.scope),
        query.model_dump(mode="json"),
        [asdict(account) for account in sorted(accounts, key=lambda row: row.id)],
        proof,
    )
    return OwnerSelection(query, context.scope, identities, key, proof)


async def current_owner(context: AnalyticsReadContext, selection: OwnerSelection) -> OwnerSelection:
    require_reader(context, selection.tenant)
    current = await select_owner(context, selection.query)
    if (
        not hmac.compare_digest(current.scope_key, selection.scope_key)
        or current.account_ids != selection.account_ids
        or current.authority_revision != selection.authority_revision
    ):
        raise FinancialConflict("Analytics scope changed")
    return current


def eligible(value: financial_history.FinancialRecord, selection: OwnerSelection) -> bool:
    tx, query = value.transaction, selection.query
    return (
        tx.account_id in selection.account_ids
        and query.start <= tx.transaction_date < query.end_exclusive
        and (query.currency is None or tx.amount.currency == query.currency)
        and (tx.status == "posted" or (query.include_pending and tx.status == "pending"))
    )


async def owner_records(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    cursor: UUID | None = None,
    limit: int = 25,
) -> OwnerWindow:
    selection = await current_owner(context, selection)
    if type(limit) is not int or not 1 <= limit <= 25:
        raise FinancialValidation("Invalid analytics window")
    if cursor is not None and not isinstance(cursor, UUID):
        raise FinancialValidation("Invalid analytics cursor")
    following = "" if cursor is None else "AND t.id>CAST(:cursor AS uuid)"
    headers = (
        (
            await reader_execute(
                context,
                "owner_headers",
                text(f"""WITH headers AS MATERIALIZED (
      SELECT t.id,t.tenant_id,t.account_id,t.source_workspace_id,t.source_revision,
       t.classification_revision,t.allocation_revision,t.allocation_state
      FROM app.transactions t
      WHERE t.tenant_id=:tenant AND t.source_workspace_id=ANY(CAST(:workspaces AS uuid[]))
       AND t.account_id=ANY(CAST(:accounts AS uuid[])) {following}
       AND t.id NOT IN (SELECT app.reconciliation_excluded(:tenant,CAST(:workspaces AS uuid[]),'transaction'))
      ORDER BY t.id LIMIT :limit
      )
      SELECT h.*,v.transaction_id AS current_version_id,v.transaction_date,v.status,
       v.currency,v.currency_exponent
      FROM headers h LEFT JOIN LATERAL (
       SELECT v.transaction_id,v.transaction_date,v.status,v.currency,v.currency_exponent
       FROM app.transaction_versions v
       WHERE v.tenant_id=h.tenant_id AND v.transaction_id=h.id AND v.revision=h.source_revision
        AND v.source_workspace_id=h.source_workspace_id OFFSET 0
      ) v ON true ORDER BY h.id"""),
                {
                    "tenant": context.scope.tenant_id,
                    "workspaces": list(selection.query.workspace_ids),
                    "accounts": list(selection.account_ids),
                    "cursor": cursor,
                    "limit": limit + 1,
                },
            )
        )
        .mappings()
        .all()
    )
    scope = WorkspaceScope(context.scope, "unified", selection.query.workspace_ids)
    bounded = headers[:limit]
    query = selection.query
    scanned = []
    for header in bounded:
        # Preserve the authorized header window/cursor. Only avoid expensive
        # projections that cannot enter this query, never skip unknown purpose,
        # enrichment or economic treatment. Both relations retain their RLS.
        if header["current_version_id"] is None:
            raise FinancialAccessDenied("Current analytics source unavailable")
        if (
            header["account_id"] in selection.account_ids
            and query.start <= header["transaction_date"] < query.end_exclusive
            and (query.currency is None or header["currency"] == query.currency)
            and (
                header["status"] == "posted"
                or (query.include_pending and header["status"] == "pending")
            )
        ):
            scanned.append(await financial_history.record(context, scope, header["id"]))
    # Recheck freshly hydrated facts too; header metadata is never financial
    # authority and may not replace the existing current-source projections.
    items = tuple(value for value in scanned if eligible(value, selection))
    continuation = bounded[-1]["id"] if len(headers) > limit else None
    revision = digest(
        "owner-window-v2",
        selection.scope_key,
        cursor,
        limit,
        [dict(header) for header in bounded],
        [value.model_dump(mode="json") for value in scanned],
        continuation,
    )
    evidence = tuple(
        EvidenceRef(
            kind="owner",
            object_id=value.transaction.id,
            scope_key=selection.scope_key,
            revision=digest(
                "owner-evidence-v1", selection.scope_key, value.model_dump(mode="json")
            ),
        )
        for value in items
    )
    return OwnerWindow(
        items,
        evidence,
        selection.scope_key,
        revision,
        digest("owner-cache-v1", selection.scope_key, revision, cursor, limit),
        cursor,
        limit,
        continuation,
    )


async def resolve_owner_evidence(
    context: VerifiedTenantTransaction, selection: OwnerSelection, reference: EvidenceRef
) -> financial_history.FinancialRecord:
    selection = await current_owner(context, selection)
    if reference.kind != "owner" or reference.scope_key != selection.scope_key:
        raise FinancialAccessDenied("Evidence access denied")
    scope = WorkspaceScope(context.scope, "unified", selection.query.workspace_ids)
    if (
        await scalar(
            context,
            "SELECT app.reconciliation_current(:tenant,:id,'transaction')",
            {"tenant": context.scope.tenant_id, "id": reference.object_id},
        )
        is not True
    ):
        raise FinancialAccessDenied("Evidence access denied")
    value = await financial_history.record(context, scope, reference.object_id)
    if not eligible(value, selection):
        raise FinancialAccessDenied("Evidence access denied")
    if reference.revision != digest(
        "owner-evidence-v1", selection.scope_key, value.model_dump(mode="json")
    ):
        raise FinancialConflict("Evidence revision changed")
    return value


async def validate_owner_cache(
    context: VerifiedTenantTransaction, selection: OwnerSelection, cached: OwnerWindow
) -> OwnerWindow:
    current = await owner_records(context, selection, cached.cursor, cached.limit)
    if cached.scope_key != current.scope_key:
        raise FinancialAccessDenied("Cached analytics scope denied")
    if cached.cache_key != current.cache_key or cached.revision != current.revision:
        raise FinancialConflict("Cached analytics changed")
    return current  # Never deliver caller-supplied cached financial payloads.


def recipient_data(value: Any) -> dict[str, Any]:
    keys = {"status", "reason", "metric", "coverage", "items", "totals", "groups", "revision"}
    fields = {
        "id",
        "business_id",
        "amount_minor",
        "currency",
        "currency_exponent",
        "date",
        "merchant",
        "purpose",
    }
    if (
        not isinstance(value, dict)
        or set(value) != keys
        or value["metric"] != "granted_business_expenses_v1"
        or value["coverage"] != "selected_grants_only"
        or value["status"] not in {"ready", "withheld"}
        or value["reason"] not in {None, "unproven_overlap", "canonical_proof_unavailable"}
        or not isinstance(value["revision"], str)
        or not re.fullmatch(r"[a-f0-9]{64}", value["revision"])
    ):
        raise FinancialValidation("Invalid derived projection")
    if (value["status"] == "ready") != (value["reason"] is None):
        raise FinancialValidation("Invalid derived projection")
    for collection in ("items", "totals", "groups"):
        if not isinstance(value[collection], list) or len(value[collection]) > 100:
            raise FinancialValidation("Invalid derived projection")
        for row in value[collection]:
            expected = (
                fields
                if collection == "items"
                else {"business_id", "currency", "currency_exponent", "amount_minor", "count"}
            )
            if collection == "groups":
                expected = expected | {"date", "merchant"}
            if not isinstance(row, dict) or set(row) != expected:
                raise FinancialValidation("Invalid derived projection")
            if (
                row["currency"] not in {"USD", "EUR"}
                or type(row["currency_exponent"]) is not int
                or row["currency_exponent"] != 2
                or not isinstance(row["amount_minor"], str)
                or not re.fullmatch(r"-?[0-9]{1,24}", row["amount_minor"])
            ):
                raise FinancialValidation("Invalid derived projection")
            if collection == "items" and (
                row["purpose"] != "business" or int(row["amount_minor"]) >= 0
            ):
                raise FinancialValidation("Invalid expense projection")
            Money(int(row["amount_minor"]), row["currency"], row["currency_exponent"])
            if collection != "items" and (
                int(row["amount_minor"]) < 0
                or type(row["count"]) is not int
                or not 1 <= row["count"] <= 100
            ):
                raise FinancialValidation("Invalid expense projection")
    if value["status"] == "withheld" and (value["totals"] or value["groups"]):
        raise FinancialValidation("Invalid withheld projection")
    return value


async def select_recipient(
    context: VerifiedTenantTransaction, query: RecipientQuery
) -> RecipientSelection:
    require(context)
    query = RecipientQuery.model_validate(query.model_dump())
    data = recipient_data(
        await scalar(
            context,
            "SELECT app.analytics_recipient_selected(:business,CAST(:ids AS uuid[]))",
            {"business": query.business_id, "ids": list(query.projection_ids)},
        )
    )
    key = digest(
        "recipient-scope-v1", asdict(context.scope), query.model_dump(mode="json"), data["revision"]
    )
    return RecipientSelection(query, context.scope, key, data["revision"])


async def recipient_summary(
    context: VerifiedTenantTransaction, selection: RecipientSelection
) -> RecipientSummary:
    require(context, selection.tenant)
    data = recipient_data(
        await scalar(
            context,
            "SELECT app.analytics_recipient_selected(:business,CAST(:ids AS uuid[]))",
            {"business": selection.query.business_id, "ids": list(selection.query.projection_ids)},
        )
    )
    key = digest(
        "recipient-scope-v1",
        asdict(context.scope),
        selection.query.model_dump(mode="json"),
        data["revision"],
    )
    if key != selection.scope_key or data["revision"] != selection.authority_revision:
        raise FinancialConflict("Analytics scope changed")
    evidence = tuple(
        EvidenceRef(
            kind="recipient",
            object_id=UUID(value["id"]),
            scope_key=key,
            revision=digest("recipient-evidence-v1", key, value),
        )
        for value in data["items"]
    )
    return RecipientSummary(data, evidence, key, digest("recipient-cache-v1", key, data))


async def resolve_recipient_evidence(
    context: VerifiedTenantTransaction, selection: RecipientSelection, reference: EvidenceRef
) -> dict[str, Any]:
    current = await recipient_summary(context, selection)
    if reference.kind != "recipient" or reference.scope_key != current.scope_key:
        raise FinancialAccessDenied("Evidence access denied")
    for value in current.data["items"]:
        if value["id"] == str(reference.object_id):
            if reference.revision != digest("recipient-evidence-v1", current.scope_key, value):
                raise FinancialConflict("Evidence revision changed")
            return dict(value)
    raise FinancialAccessDenied("Evidence access denied")


async def validate_recipient_cache(
    context: VerifiedTenantTransaction, selection: RecipientSelection, cached: RecipientSummary
) -> RecipientSummary:
    current = await recipient_summary(context, selection)
    if cached.scope_key != current.scope_key:
        raise FinancialAccessDenied("Cached analytics scope denied")
    if cached.cache_key != current.cache_key:
        raise FinancialConflict("Cached analytics changed")
    return current
