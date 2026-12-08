"""Current Owner/consent checked local imports; previews are never persisted."""

import hashlib
import json
from dataclasses import asdict
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialConflict, FinancialValidation
from fincopilot_financial_domain.models import AccountInput
from sqlalchemy import text

from fincopilot_api import finance
from fincopilot_api.finance_contracts import AccountView
from fincopilot_api.manual_csv import ParsedCsv, parse_csv, unsafe_text
from fincopilot_api.manual_import_contracts import (
    CsvConfirmRequest,
    CsvImportReceipt,
    CsvIssue,
    CsvPreview,
    CsvPreviewRequest,
    CsvPreviewRow,
    ManualAccountCreate,
)
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import resolve_scope


def digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()


def input_digest(value: CsvPreviewRequest) -> str:
    return digest(
        {
            "account": value.account_id,
            "csv_sha256": hashlib.sha256(value.csv_text.encode()).hexdigest(),
            "mapping": value.mapping.model_dump(),
        }
    )


async def create_account(
    context: VerifiedTenantTransaction, value: ManualAccountCreate
) -> AccountView:
    context.require_scope(context.scope)
    if unsafe_text(value.name):
        raise FinancialValidation("Invalid manual account name")
    details = AccountInput(
        str(value.request_id),
        value.name,
        value.currency,
        2,
        value.account_type,
        value.ownership,
        value.usage,
    )
    identity = await context.session.scalar(
        text("SELECT app.manual_account_create(:workspace,:request,CAST(:data AS jsonb))"),
        {
            "workspace": value.workspace_id,
            "request": value.request_id,
            "data": json.dumps(asdict(details)),
        },
    )
    scope = await resolve_scope(context, "workspace", [value.workspace_id])
    return AccountView.from_entity(
        await finance.get_account(context, scope, identity), context.scope.tenant_id
    )


async def prepare(
    context: VerifiedTenantTransaction, value: CsvPreviewRequest
) -> tuple[CsvPreview, ParsedCsv]:
    context.require_scope(context.scope)
    account = await context.session.scalar(
        text("SELECT to_jsonb(app.manual_require(:id))"), {"id": value.account_id}
    )
    scope = await resolve_scope(context, "workspace", [UUID(account["source_workspace_id"])])
    view = AccountView.from_entity(
        await finance.get_account(context, scope, value.account_id), context.scope.tenant_id
    )
    if view.currency not in {"USD", "EUR"}:
        raise FinancialValidation("Unsupported manual source currency")
    parsed = parse_csv(value.csv_text, value.mapping, view.currency)
    issues = list(parsed.issues)
    rows: list[CsvPreviewRow] = []
    prior: dict[str, str] = {}
    signatures = [digest(row.facts.to_json()) for row in parsed.rows]
    for row, signature in zip(parsed.rows, signatures, strict=True):
        facts = row.facts
        candidate = await context.session.scalar(
            text("SELECT app.manual_candidates(:account,:hash,:day,:amount,:description)"),
            {
                "account": value.account_id,
                "hash": row.source_hash,
                "day": facts.transaction_date,
                "amount": facts.normalized().amount_minor,
                "description": facts.merchant_name,
            },
        )
        if row.source_hash is not None:
            previous = prior.get(row.source_hash)
            if (previous is not None and previous != signature) or (
                candidate["transaction_id"] is not None and candidate["source_digest"] != signature
            ):
                issues.append(CsvIssue(row=row.position, reason="source_id_conflict"))
            prior[row.source_hash] = signature
        rows.append(
            CsvPreviewRow(
                row=row.position,
                date=facts.transaction_date,
                amount_minor=str(facts.normalized().amount_minor),
                currency="USD" if view.currency == "USD" else "EUR",
                description=facts.merchant_name or "",
                has_source_id=row.source_hash is not None,
                already_imported=candidate["transaction_id"] is not None,
                possible_duplicates=candidate["candidates"],
                repeated_in_file=signatures.count(signature) > 1,
            )
        )
    proof = await context.session.scalar(
        text("SELECT app.manual_preview_proof(:account)"), {"account": value.account_id}
    )
    # The current account namespace/source and actual candidate IDs are included;
    # no client-submitted normalized facts or duplicate decisions are authoritative.
    receipt_digest = digest(
        {
            "input": input_digest(value),
            "account": view.model_dump(),
            "rows": [row.model_dump() for row in rows],
            "issues": [issue.model_dump() for issue in issues],
            "proof": proof,
        }
    )
    return CsvPreview(
        tenant_id=context.scope.tenant_id,
        account=view,
        digest=receipt_digest,
        rows=rows,
        issues=issues,
        requires_acknowledgment=[
            row.row
            for row in rows
            if not row.already_imported and (row.possible_duplicates or row.repeated_in_file)
        ],
    ), parsed


async def preview(context: VerifiedTenantTransaction, value: CsvPreviewRequest) -> CsvPreview:
    return (await prepare(context, value))[0]


async def confirm(context: VerifiedTenantTransaction, value: CsvConfirmRequest) -> CsvImportReceipt:
    context.require_scope(context.scope)
    if not value.confirmed:
        raise FinancialValidation("Explicit import confirmation required")
    content_digest = input_digest(value)
    old = await context.session.scalar(
        text("SELECT app.manual_batch_existing(:account,:request,:digest)"),
        {"account": value.account_id, "request": value.request_id, "digest": content_digest},
    )
    if old is not None:
        return CsvImportReceipt.model_validate(old)
    result, parsed = await prepare(context, value)
    if result.issues:
        raise FinancialValidation("Resolve CSV validation issues before import")
    if result.digest != value.preview_digest:
        raise FinancialConflict("Preview changed; review current rows again")
    if set(value.acknowledged_rows) != set(result.requires_acknowledgment) or len(
        value.acknowledged_rows
    ) != len(set(value.acknowledged_rows)):
        raise FinancialConflict("Review each uncertain duplicate explicitly")
    identities = []
    created = 0
    for row in parsed.rows:
        stored = await context.session.scalar(
            text(
                "SELECT app.manual_import_row(:account,:request,:position,:hash,:digest,CAST(:facts AS jsonb))"
            ),
            {
                "account": value.account_id,
                "request": value.request_id,
                "position": row.position,
                "hash": row.source_hash,
                "digest": digest(row.facts.to_json()),
                "facts": json.dumps(row.facts.to_json()),
            },
        )
        identities.append(UUID(stored["id"]))
        created += int(stored["created"])
    stored = await context.session.scalar(
        text(
            "SELECT app.manual_import_complete(:account,:request,:digest,:created,:unchanged,CAST(:transactions AS uuid[]),CAST(:review AS jsonb))"
        ),
        {
            "account": value.account_id,
            "request": value.request_id,
            "digest": content_digest,
            "created": created,
            "unchanged": len(identities) - created,
            "transactions": identities,
            "review": json.dumps(
                {
                    "preview_digest": value.preview_digest,
                    "acknowledged_rows": value.acknowledged_rows,
                }
            ),
        },
    )
    return CsvImportReceipt.model_validate(stored)
