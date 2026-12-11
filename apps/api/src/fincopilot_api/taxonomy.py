"""Explicit category-only decisions and mappings; no network or classification side effects."""

import json
from typing import Any
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import text_value
from fincopilot_financial_domain.taxonomy import CATEGORIES, CategoryProjection, project_category
from sqlalchemy import text

from fincopilot_api.analytics_read_context import (
    AnalyticsReadContext,
    require_reader,
)
from fincopilot_api.tenancy import VerifiedTenantTransaction


async def catalogue(context: VerifiedTenantTransaction, version: int = 1) -> dict[str, Any]:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.taxonomy_catalogue(:version)"), {"version": version}
    )
    if not isinstance(value, dict):
        raise FinancialValidation("Invalid category catalogue")
    return value


async def publish_mapping(
    context: VerifiedTenantTransaction,
    binding: UUID,
    schema: str,
    expected_revision: int,
    mappings: dict[str, str],
    request_id: UUID,
) -> UUID:
    context.require_scope(context.scope)
    text_value(schema, 100)
    if not isinstance(mappings, dict) or not 0 <= len(mappings) <= 100:
        raise FinancialValidation("Invalid category mapping")
    for label, code in mappings.items():
        text_value(label, 255)
        if code not in CATEGORIES or code == "activity":
            raise FinancialValidation("Unknown category identity")
    value = await context.session.scalar(
        text(
            "SELECT app.taxonomy_publish_mapping(:binding,:schema,:revision,CAST(:entries AS jsonb),:key)"
        ),
        {
            "binding": binding,
            "schema": schema,
            "revision": expected_revision,
            "entries": json.dumps(mappings),
            "key": request_id,
        },
    )
    return UUID(str(value))


async def snapshot(context: AnalyticsReadContext, transaction: UUID) -> dict[str, Any]:
    require_reader(context, context.scope)
    value = await context.session.scalar(
        text("SELECT app.taxonomy_snapshot(:target)"), {"target": transaction}
    )
    if not isinstance(value, dict):
        raise FinancialValidation("Invalid category snapshot")
    return value


async def effective(context: VerifiedTenantTransaction, transaction: UUID) -> CategoryProjection:
    return project_category(await snapshot(context, transaction))


async def confirm(
    context: VerifiedTenantTransaction,
    transaction: UUID,
    source_revision: int,
    classification_revision: int,
    category_revision: int,
    category_code: str,
    request_id: UUID,
) -> UUID:
    context.require_scope(context.scope)
    if category_code not in CATEGORIES or category_code == "activity":
        raise FinancialValidation("Unknown category identity")
    value = await context.session.scalar(
        text("SELECT app.taxonomy_confirm(:target,:source,:legacy,:revision,:code,:key)"),
        {
            "target": transaction,
            "source": source_revision,
            "legacy": classification_revision,
            "revision": category_revision,
            "code": category_code,
            "key": request_id,
        },
    )
    return UUID(str(value))


async def history(
    context: VerifiedTenantTransaction, transaction: UUID, limit: int = 50, offset: int = 0
) -> list[dict[str, Any]]:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.taxonomy_history(:target,:limit,:offset)"),
        {"target": transaction, "limit": limit, "offset": offset},
    )
    if not isinstance(value, list):
        raise FinancialValidation("Invalid category history")
    return value
