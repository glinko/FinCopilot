"""Bounded local history and explicit projections; no acquisition or provider I/O."""

from dataclasses import asdict
from datetime import date
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.attribution import assess
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.taxonomy import project_category
from pydantic import Field
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api import attribution, data_quality, finance, taxonomy
from fincopilot_api.analytics_read_context import AnalyticsReadContext, reader_execute
from fincopilot_api.contracts import ApiModel
from fincopilot_api.finance_contracts import TransactionDetail, TransactionView
from fincopilot_api.finance_routes import detail
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import WorkspaceScope


class HistoryFilter(ApiModel):
    account_id: UUID | None = None
    search: str = Field(default="", max_length=100)
    category: str | None = Field(default=None, max_length=63)
    purpose: Literal["personal", "business", "mixed", "transfer", "unknown"] | None = None
    bank_status: Literal["pending", "posted", "removed"] | None = None
    enrichment_status: (
        Literal[
            "pending", "partial", "complete", "not_applicable", "unsupported", "failed", "unknown"
        ]
        | None
    ) = None
    category_state: Literal["confirmed", "suggested", "unknown"] | None = None
    needs_review: bool | None = None
    start: date | None = None
    end: date | None = None


class CategoryView(ApiModel):
    code: str
    label: str
    state: str
    source: str
    confirmed: bool
    needs_review: bool
    reason: str | None
    source_alignment: str


class PurposeView(ApiModel):
    purpose: str
    confirmed: bool
    needs_review: bool
    review_state: str
    reasons: list[str]
    review_revision: int
    input_token: str


class FinancialRecord(ApiModel):
    transaction: TransactionDetail
    category: CategoryView
    category_revision: int | None
    purpose: PurposeView
    enrichment_access: Literal["available", "unavailable"]
    enrichment_status: Literal[
        "pending", "partial", "complete", "not_applicable", "unsupported", "failed", "unknown"
    ] = "unknown"


class HistoryPage(ApiModel):
    tenant_id: UUID
    items: list[FinancialRecord]
    next_cursor: UUID | None
    scanned: int
    # Continuation is through a bounded authorized source window. An empty
    # filtered page is not evidence that the rest of local/bank history is empty.
    coverage: Literal["bounded_local_window"] = "bounded_local_window"
    provider_calls: Literal[0] = 0


class SourceHistory(ApiModel):
    tenant_id: UUID
    items: list[TransactionView]
    has_more: bool
    offset: int


async def record(
    context: AnalyticsReadContext, scope: WorkspaceScope, identity: UUID
) -> FinancialRecord:
    # Check the selected scope before any private fixed-function projection.
    await finance.get_transaction(context, scope, identity)
    purpose_row = await attribution.snapshot(context, identity)
    category_row = None
    try:
        async with context.session.begin_nested():
            category_row = await taxonomy.snapshot(context, identity)
    except DBAPIError as error:
        if getattr(error.orig, "sqlstate", None) != "42501":
            raise
        # Enrichment authority is independent from retained bank access. Its
        # denial never reveals labels/observations or hides permitted bank facts.
    view = await detail(context, scope, identity)
    if category_row is not None:
        projected = project_category(category_row)
        category = CategoryView(
            code=projected.category_code,
            label=projected.category_label,
            state=projected.state,
            source=projected.source,
            confirmed=projected.confirmed,
            needs_review=projected.needs_review,
            reason=projected.reason,
            source_alignment=projected.source_alignment,
        )
    else:
        category = CategoryView(
            code="uncategorized",
            label="Unavailable",
            state="unknown",
            source="unknown",
            confirmed=False,
            needs_review=True,
            reason="enrichment_access_unavailable",
            source_alignment="unknown",
        )
    assessment = assess(
        purpose_row,
        category.code if not category.confirmed or not category.needs_review else "uncategorized",
    )
    values = asdict(assessment)
    values.pop("source_revision")
    values.pop("rule_version")
    enrichment = None
    if category_row is not None:
        enrichment = (
            (
                await reader_execute(
                    context,
                    "enrichment_metadata",
                    text(data_quality.ENRICHMENT),
                    {
                        "tenant": context.scope.tenant_id,
                        "target": identity,
                        "revision": view.source_revision,
                    },
                )
            )
            .mappings()
            .one_or_none()
        )
    return FinancialRecord(
        transaction=view,
        category=category,
        category_revision=category_row["category_revision"] if category_row is not None else None,
        purpose=PurposeView.model_validate(values),
        enrichment_access="available" if category_row is not None else "unavailable",
        enrichment_status=enrichment["status"] if enrichment is not None else "unknown",
    )


def matches(value: FinancialRecord, filters: HistoryFilter) -> bool:
    tx = value.transaction
    category_state = (
        "confirmed"
        if value.category.confirmed and not value.category.needs_review
        else "suggested"
        if value.category.state != "unknown" and value.category.code != "uncategorized"
        else "unknown"
    )
    needs_review = value.purpose.needs_review or value.category.needs_review
    return all(
        (
            filters.account_id is None or tx.account_id == filters.account_id,
            not filters.search or filters.search.casefold() in (tx.merchant_name or "").casefold(),
            filters.category is None or value.category.code == filters.category,
            filters.purpose is None or value.purpose.purpose == filters.purpose,
            filters.bank_status is None or tx.status == filters.bank_status,
            filters.enrichment_status is None
            or value.enrichment_status == filters.enrichment_status,
            filters.category_state is None or category_state == filters.category_state,
            filters.needs_review is None or filters.needs_review == needs_review,
            filters.start is None or tx.transaction_date >= filters.start,
            filters.end is None or tx.transaction_date <= filters.end,
        )
    )


WINDOW = """
WITH page AS MATERIALIZED (
 SELECT t.id FROM app.transactions t
 WHERE t.tenant_id=:tenant AND t.source_workspace_id=ANY(CAST(:ids AS uuid[]))
  AND (CAST(:cursor AS uuid) IS NULL OR t.id>:cursor)
  AND (CAST(:account AS uuid) IS NULL OR t.account_id=:account)
  AND t.id NOT IN (SELECT app.reconciliation_excluded(:tenant,CAST(:ids AS uuid[]),'transaction'))
 ORDER BY t.id LIMIT :limit
) SELECT id FROM page ORDER BY id
"""


async def page(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    filters: HistoryFilter,
    cursor: UUID | None = None,
    limit: int = 25,
) -> HistoryPage:
    finance.check_scope(context, scope)
    if filters.start and filters.end and filters.start > filters.end:
        raise FinancialValidation("Invalid history period")
    if type(limit) is not int or not 1 <= limit <= 25:
        raise FinancialValidation("Invalid history window")
    if filters.account_id is not None:
        await finance.get_account(context, scope, filters.account_id)
    ids = (
        (
            await context.session.execute(
                text(WINDOW),
                {
                    "tenant": context.scope.tenant_id,
                    "ids": list(scope.workspace_ids),
                    "cursor": cursor,
                    "account": filters.account_id,
                    "limit": limit + 1,
                },
            )
        )
        .scalars()
        .all()
    )
    items = []
    for identity in ids[:limit]:
        value = await record(context, scope, identity)
        if matches(value, filters):
            items.append(value)
    return HistoryPage(
        tenant_id=context.scope.tenant_id,
        items=items,
        scanned=min(len(ids), limit),
        next_cursor=ids[limit - 1] if len(ids) > limit else None,
    )


async def source_history(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    identity: UUID,
    limit: int = 25,
    offset: int = 0,
) -> SourceHistory:
    finance.pagination(limit, offset)
    current = await finance.get_transaction(context, scope, identity)
    # Reuse the fixed Owner/consent lock before reading historical bank facts.
    await attribution.snapshot(context, identity)
    rows = (
        (
            await context.session.execute(
                text("""
        SELECT t.*,v.revision AS history_revision,v.source_amount_minor,v.source_sign,
         v.transaction_date,v.status,v.merchant_name,v.provider_category
        FROM app.transactions t JOIN LATERAL (
         SELECT * FROM app.transaction_versions v WHERE v.tenant_id=t.tenant_id
          AND v.transaction_id=t.id AND v.source_workspace_id=t.source_workspace_id
         ORDER BY v.revision DESC LIMIT :limit OFFSET :offset
        ) v ON true WHERE t.tenant_id=:tenant AND t.id=:id
         AND t.source_workspace_id=:workspace ORDER BY v.revision DESC
    """),
                {
                    "tenant": context.scope.tenant_id,
                    "id": identity,
                    "workspace": current.source_workspace_id,
                    "limit": limit + 1,
                    "offset": offset,
                },
            )
        )
        .mappings()
        .all()
    )
    values = []
    for row in rows[:limit]:
        value = TransactionView.from_entity(
            finance.transaction_entity(row), context.scope.tenant_id
        )
        value.source_revision = row["history_revision"]
        # Current decisions are never represented as decisions of an old version.
        value.classification_revision = 0
        value.allocation_revision = 0
        value.allocation_state = "unresolved"
        values.append(value)
    return SourceHistory(
        tenant_id=context.scope.tenant_id, items=values, has_more=len(rows) > limit, offset=offset
    )
