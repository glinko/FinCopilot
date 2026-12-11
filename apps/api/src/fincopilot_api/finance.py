"""Scoped canonical repository; no provider SDK, raw payload or client-side math."""

import json
from dataclasses import asdict
from datetime import timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from fincopilot_financial_domain.entities import Account, Connection, Transaction
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.models import (
    AccountInput,
    Allocation,
    BalanceInput,
    ClassificationInput,
    Provenance,
    SourceFacts,
    text_value,
    validate_allocations,
    validate_confidence,
)
from fincopilot_financial_domain.money import Money
from sqlalchemy import RowMapping, text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.analytics_read_context import (
    AnalyticsReadContext,
    reader_execute,
    require_reader,
)
from fincopilot_api.tenancy import TenantAccessDenied, VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import (
    WorkspaceScope,
    authorize_read_source,
    authorize_source,
)


def check_scope(context: VerifiedTenantTransaction, scope: WorkspaceScope) -> None:
    try:
        context.require_scope(scope.tenant)
    except TenantAccessDenied:
        raise FinancialAccessDenied("Source access denied") from None


def check_read_scope(context: AnalyticsReadContext, scope: WorkspaceScope) -> None:
    require_reader(context, scope.tenant)


def money(row: RowMapping, field: str) -> Money | None:
    value = row[field]
    return None if value is None else Money(value, row["currency"], row["currency_exponent"])


def account_entity(row: RowMapping) -> Account:
    return Account(
        row["id"],
        row["connection_id"],
        row["source_workspace_id"],
        AccountInput(
            row["external_id"],
            row["name"],
            row["currency"],
            row["currency_exponent"],
            row["account_type"],
            row["ownership"],
            row["usage"],
        ),
        row["provider"],
    )


def transaction_entity(row: RowMapping) -> Transaction:
    facts = SourceFacts(
        Money(row["source_amount_minor"], row["currency"], row["currency_exponent"]),
        row["source_sign"],
        row["transaction_date"],
        row["status"],
        row["merchant_name"],
        row["provider_category"],
    )
    return Transaction(
        row["id"],
        row["account_id"],
        row["source_workspace_id"],
        row["external_id"],
        row["source_revision"],
        row["allocation_revision"],
        row["classification_revision"],
        row["allocation_state"],
        facts,
    )


async def call(
    context: VerifiedTenantTransaction, query: str, parameters: dict[str, object]
) -> UUID:
    context.require_scope(context.scope)
    # Query strings are fixed at call sites. Parameters never become SQL or logs.
    try:
        result = (await context.session.execute(text(query), parameters)).scalar_one()
        if not isinstance(result, UUID):
            raise FinancialValidation("Financial operation returned no identity")
        return result
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if state in {"40001", "23505"}:
            raise FinancialConflict("Financial revision/identity conflict") from None
        if state == "42501":
            raise FinancialAccessDenied("Source access denied") from None
        if state in {"23514", "23502", "23503", "22003", "22P02", "22007", "22008"}:
            raise FinancialValidation("Financial constraint rejected the operation") from None
        raise


async def get_account(
    context: AnalyticsReadContext, scope: WorkspaceScope, account_id: UUID
) -> Account:
    check_read_scope(context, scope)
    row = (
        (
            await reader_execute(
                context,
                "accounts",
                text(
                    "SELECT * FROM app.accounts WHERE tenant_id=:tenant AND id=:id AND source_workspace_id=ANY(CAST(:ids AS uuid[]))"
                ),
                {
                    "tenant": context.scope.tenant_id,
                    "id": account_id,
                    "ids": list(scope.workspace_ids),
                },
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise FinancialAccessDenied("Source access denied")
    authorize_read_source(context, scope, row["source_workspace_id"])
    return account_entity(row)


async def list_accounts(
    context: VerifiedTenantTransaction, scope: WorkspaceScope, limit: int = 50, offset: int = 0
) -> list[Account]:
    check_scope(context, scope)
    pagination(limit, offset)
    rows = (
        (
            await context.session.execute(
                text(
                    "SELECT * FROM app.accounts WHERE tenant_id=:tenant AND source_workspace_id=ANY(CAST(:ids AS uuid[])) "
                    "AND id NOT IN (SELECT app.reconciliation_excluded(:tenant,CAST(:ids AS uuid[]),'account')) "
                    "ORDER BY id LIMIT :limit OFFSET :offset"
                ),
                {
                    "tenant": context.scope.tenant_id,
                    "ids": list(scope.workspace_ids),
                    "limit": limit,
                    "offset": offset,
                },
            )
        )
        .mappings()
        .all()
    )
    return [account_entity(row) for row in rows]


def pagination(limit: int, offset: int) -> None:
    if (
        type(limit) is not int
        or type(offset) is not int
        or not 1 <= limit <= 100
        or not 0 <= offset <= 10000
    ):
        raise FinancialValidation("Pagination exceeds bounds")


TRANSACTION_SELECT = (
    "SELECT t.*,v.source_amount_minor,v.source_sign,v.transaction_date,v.status,v.merchant_name,v.provider_category "
    "FROM app.transactions t JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision "
)

# Bound authorized headers before current-version lookups. Both relations still
# apply RLS in one statement snapshot. Existing current-version/source FKs ensure
# exactly one equally visible version per header; preserve global UUID ordering.
TRANSACTION_PAGE_SELECT = """
WITH page AS MATERIALIZED (
  SELECT t.* FROM app.transactions t
  WHERE t.tenant_id=:tenant AND t.source_workspace_id=ANY(CAST(:ids AS uuid[]))
    AND t.id NOT IN (SELECT app.reconciliation_excluded(:tenant,CAST(:ids AS uuid[]),'transaction'))
  ORDER BY t.id LIMIT :limit OFFSET :offset
)
SELECT t.*,v.source_amount_minor,v.source_sign,v.transaction_date,v.status,v.merchant_name,v.provider_category
FROM page t JOIN LATERAL (
  SELECT v.source_amount_minor,v.source_sign,v.transaction_date,v.status,v.merchant_name,v.provider_category
  FROM app.transaction_versions v
  WHERE v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
    AND v.source_workspace_id=t.source_workspace_id OFFSET 0
) v ON true
ORDER BY t.id
"""

DETAIL_SELECT = """
SELECT t.*,v.source_amount_minor,v.source_sign,v.transaction_date,v.status,v.merchant_name,v.provider_category,
  (SELECT jsonb_build_object('id',c.id,'revision',c.revision,'source_revision',c.source_revision,
    'purpose',c.purpose,'category',c.category,'economic_type',c.economic_type,'tax_review_status',c.tax_review_status,
    'provenance',c.provenance,'confidence',c.confidence::text,'model_version',c.model_version,'review_status',c.review_status)
   FROM app.classifications c WHERE c.tenant_id=t.tenant_id AND c.id=t.effective_classification_id) AS classification_data,
  (SELECT jsonb_build_object('id',s.id,'revision',s.revision,'source_revision',s.source_revision,'entries',
    (SELECT jsonb_agg(jsonb_build_object('workspace_id',p.workspace_id,'purpose',p.purpose,'amount',
      jsonb_build_object('amount_minor',p.amount_minor::text,'currency',p.currency,'currency_exponent',p.currency_exponent)) ORDER BY p.ordinal)
     FROM app.transaction_allocations p WHERE p.tenant_id=s.tenant_id AND p.set_id=s.id))
   FROM app.allocation_sets s WHERE s.tenant_id=t.tenant_id AND s.id=t.active_allocation_set_id) AS allocation_data
FROM app.transactions t JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
WHERE t.tenant_id=:tenant AND t.id=:id AND t.source_workspace_id=ANY(CAST(:ids AS uuid[]))
"""


async def detail_row(
    context: AnalyticsReadContext, scope: WorkspaceScope, transaction_id: UUID
) -> RowMapping:
    check_read_scope(context, scope)
    row = (
        (
            await reader_execute(
                context,
                "transaction_detail",
                text(DETAIL_SELECT),
                {
                    "tenant": context.scope.tenant_id,
                    "id": transaction_id,
                    "ids": list(scope.workspace_ids),
                },
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise FinancialAccessDenied("Source access denied")
    authorize_read_source(context, scope, row["source_workspace_id"])
    return row


async def get_transaction(
    context: AnalyticsReadContext, scope: WorkspaceScope, transaction_id: UUID
) -> Transaction:
    check_read_scope(context, scope)
    row = (
        (
            await reader_execute(
                context,
                "transaction_detail",
                text(
                    TRANSACTION_SELECT
                    + "WHERE t.tenant_id=:tenant AND t.id=:id AND t.source_workspace_id=ANY(CAST(:ids AS uuid[]))"
                ),
                {
                    "tenant": context.scope.tenant_id,
                    "id": transaction_id,
                    "ids": list(scope.workspace_ids),
                },
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise FinancialAccessDenied("Source access denied")
    authorize_read_source(context, scope, row["source_workspace_id"])
    return transaction_entity(row)


async def list_transactions(
    context: VerifiedTenantTransaction, scope: WorkspaceScope, limit: int = 50, offset: int = 0
) -> list[Transaction]:
    check_scope(context, scope)
    pagination(limit, offset)
    rows = (
        (
            await context.session.execute(
                text(TRANSACTION_PAGE_SELECT),
                {
                    "tenant": context.scope.tenant_id,
                    "ids": list(scope.workspace_ids),
                    "limit": limit,
                    "offset": offset,
                },
            )
        )
        .mappings()
        .all()
    )
    return [transaction_entity(row) for row in rows]


async def create_connection(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    workspace_id: UUID,
    external_id: str,
    *,
    namespace_id: UUID,
) -> Connection:
    authorize_source(context, scope, workspace_id)
    text_value(external_id, 128)
    result = await call(
        context,
        "SELECT app.finance_connection(:workspace,:namespace,:external)",
        {"workspace": workspace_id, "namespace": namespace_id, "external": external_id},
    )
    return Connection(result, workspace_id, context.scope.user_id, external_id)


async def create_account(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    workspace_id: UUID,
    connection_id: UUID,
    value: AccountInput,
) -> Account:
    authorize_source(context, scope, workspace_id)
    connection = (
        await context.session.execute(
            text(
                "SELECT workspace_id FROM app.connections WHERE tenant_id=:tenant AND id=:id AND workspace_id=ANY(CAST(:ids AS uuid[]))"
            ),
            {
                "tenant": context.scope.tenant_id,
                "id": connection_id,
                "ids": list(scope.workspace_ids),
            },
        )
    ).scalar_one_or_none()
    if connection is None:
        raise FinancialAccessDenied("Connection access denied")
    authorize_source(context, scope, connection)
    result = await call(
        context,
        "SELECT app.finance_account(:workspace,:connection,CAST(:data AS jsonb))",
        {"workspace": workspace_id, "connection": connection_id, "data": json.dumps(asdict(value))},
    )
    return await get_account(context, scope, result)


async def import_transaction(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    account_id: UUID,
    external_id: str,
    value: SourceFacts,
    expected_source_revision: int = 0,
) -> Transaction:
    account = await get_account(context, scope, account_id)
    text_value(external_id, 128)
    if type(expected_source_revision) is not int or not 0 <= expected_source_revision <= 2147483647:
        raise FinancialValidation("Source revision exceeds bounds")
    result = await call(
        context,
        "SELECT app.finance_import(:workspace,:account,:external,:expected,CAST(:data AS jsonb))",
        {
            "workspace": account.source_workspace_id,
            "account": account_id,
            "external": external_id,
            "expected": expected_source_revision,
            "data": json.dumps(value.to_json()),
        },
    )
    return await get_transaction(context, scope, result)


async def finalize_allocations(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    transaction_id: UUID,
    source_revision: int,
    allocation_revision: int,
    entries: tuple[Allocation, ...],
) -> UUID:
    source = await get_transaction(context, scope, transaction_id)
    validate_allocations(source.facts.normalized(), entries)
    for entry in entries:
        # Targets require independent Owner permission, not source sharing.
        from fincopilot_api.workspace_authorization import authorize_workspace

        await authorize_workspace(context, entry.workspace_id, "manage_settings")
    return await call(
        context,
        "SELECT app.finance_finalize(:workspace,:id,:source,:allocation,CAST(:parts AS jsonb))",
        {
            "workspace": source.source_workspace_id,
            "id": transaction_id,
            "source": source_revision,
            "allocation": allocation_revision,
            "parts": json.dumps([entry.to_json() for entry in entries]),
        },
    )


async def classify(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    transaction_id: UUID,
    source_revision: int,
    classification_revision: int,
    value: ClassificationInput,
    provenance: Provenance = "user_confirmed",
    confidence: Decimal | None = None,
    model_version: str | None = None,
) -> UUID:
    source = await get_transaction(context, scope, transaction_id)
    validate_confidence(confidence)
    text_value(model_version, 100, True)
    if provenance == "accountant_reviewed" or (
        provenance == "user_confirmed" and (confidence is not None or model_version is not None)
    ):
        raise FinancialValidation("Unsupported classification authority")
    data = {
        **asdict(value),
        "source_revision": source_revision,
        "classification_revision": classification_revision,
        "provenance": provenance,
        "confidence": str(confidence) if confidence is not None else None,
        "model_version": model_version,
    }
    return await call(
        context,
        "SELECT app.finance_classify(:workspace,:id,CAST(:data AS jsonb))",
        {"workspace": source.source_workspace_id, "id": transaction_id, "data": json.dumps(data)},
    )


async def record_balance(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    account_id: UUID,
    snapshot_ref: str,
    value: BalanceInput,
) -> UUID:
    account = await get_account(context, scope, account_id)
    text_value(snapshot_ref, 128)
    expected = Money(0, account.details.currency, account.details.currency_exponent)
    for amount in (value.current, value.available, value.credit_limit, value.available_credit):
        if amount is not None:
            expected.compatible(amount)
    if account.details.account_type in {"credit_card", "loan"}:
        if value.available is not None:
            raise FinancialValidation("Available credit is not available cash")
    elif value.credit_limit is not None or value.available_credit is not None:
        raise FinancialValidation("Cash accounts cannot contain credit availability")
    data: dict[str, Any] = {
        "currency": expected.currency,
        "currency_exponent": expected.currency_exponent,
        "observed_at": value.observed_at.astimezone(timezone.utc).isoformat()
        if value.observed_at is not None
        else None,
    }
    for name, amount in [
        ("current_minor", value.current),
        ("available_minor", value.available),
        ("credit_limit_minor", value.credit_limit),
        ("available_credit_minor", value.available_credit),
    ]:
        data[name] = str(amount.amount_minor) if amount is not None else None
    return await call(
        context,
        "SELECT app.finance_balance(:workspace,:account,:ref,CAST(:data AS jsonb))",
        {
            "workspace": account.source_workspace_id,
            "account": account_id,
            "ref": snapshot_ref,
            "data": json.dumps(data),
        },
    )
