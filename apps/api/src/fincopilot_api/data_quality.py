"""Bounded, database-first quality over existing source-authorized repositories."""

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from fincopilot_financial_domain.attribution import assess as assess_attribution
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from fincopilot_financial_domain.quality import (
    AccountEvidence,
    GroupReadiness,
    Policy,
    RecordEvidence,
    Request,
    Status,
    assess,
)
from fincopilot_financial_domain.taxonomy import project_category
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api import attribution, finance, taxonomy
from fincopilot_api.telemetry.events import measured
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import WorkspaceScope, resolve_scope

MAX_ACCOUNTS = 25
MAX_RECORDS = 100


@dataclass(frozen=True, slots=True)
class AccountObservation:
    account_id: UUID
    evidence: AccountEvidence
    # These are selected, locally visible observations, not a bank sync clock.
    last_enrichment_observed_at_in_sample: datetime | None
    last_enrichment_received_at_in_sample: datetime | None
    background_sync_state: str


@dataclass(frozen=True, slots=True)
class QualityReport:
    tenant_id: UUID
    capability: str
    purpose: str
    status: Status
    accounts: tuple[AccountObservation, ...]
    groups: tuple[GroupReadiness, ...]
    accounts_truncated: bool
    records_truncated: bool
    evaluated_at: datetime
    warnings: tuple[str, ...]
    rule_version: str = "quality-v1"


ACCOUNTS = """
SELECT a.id,a.provider,a.currency,a.currency_exponent,a.source_workspace_id,a.account_type,
 b.current_minor IS NOT NULL AS balance_present,b.available_minor IS NOT NULL AS available_known,b.observed_at,b.binding_id,
 b.timestamp_source,b.timestamp_precision,
 COALESCE(l.connectivity,'unknown') AS connectivity,COALESCE(l.control,'enabled') AS control,
 COALESCE(l.source_authorization,'unknown') AS upstream_authorization,
 r.status AS sync_state
FROM app.accounts a
LEFT JOIN LATERAL (
 SELECT h.current_minor,h.available_minor,h.observed_at,h.binding_id,h.timestamp_source,h.timestamp_precision
 FROM app.balance_history h WHERE h.tenant_id=a.tenant_id AND h.display_account_id=a.id
 AND h.source_workspace_id=a.source_workspace_id AND h.source_current
 ORDER BY h.observed_at DESC NULLS LAST,h.recorded_at DESC,h.id DESC LIMIT 1
) b ON true
LEFT JOIN app.connection_lifecycle l ON l.tenant_id=a.tenant_id AND l.connection_id=a.connection_id
LEFT JOIN LATERAL (
 SELECT s.status FROM app.sync_runs s JOIN app.provider_source_bindings x
 ON x.tenant_id=s.tenant_id AND x.id=s.binding_id
 WHERE s.tenant_id=a.tenant_id AND s.workspace_id=a.source_workspace_id AND x.connection_id=a.connection_id
 ORDER BY COALESCE(s.started_at,s.finished_at) DESC NULLS LAST,s.id DESC LIMIT 1
) r ON true
WHERE a.tenant_id=:tenant AND a.source_workspace_id=ANY(CAST(:workspaces AS uuid[]))
AND a.id NOT IN (SELECT app.reconciliation_excluded(:tenant,CAST(:workspaces AS uuid[]),'account'))
ORDER BY a.id LIMIT 26
"""

RECORDS = """
WITH headers AS MATERIALIZED (
 SELECT t.* FROM app.transactions t
 WHERE t.tenant_id=:tenant AND t.account_id=ANY(CAST(:accounts AS uuid[]))
  AND t.source_workspace_id=ANY(CAST(:workspaces AS uuid[]))
  AND t.id NOT IN (SELECT app.reconciliation_excluded(:tenant,CAST(:workspaces AS uuid[]),'transaction'))
 ORDER BY t.id LIMIT 101
)
SELECT t.id,t.account_id,t.source_revision,t.classification_revision,t.allocation_revision,
 t.allocation_state,v.transaction_date,v.recorded_at,v.status
FROM headers t JOIN LATERAL (
 SELECT v.transaction_date,v.recorded_at,v.status FROM app.transaction_versions v
 WHERE v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
  AND v.source_workspace_id=t.source_workspace_id OFFSET 0
) v ON true ORDER BY t.id
"""

ENRICHMENT = """
SELECT o.status,o.observed_at,o.retrieved_at FROM app.transaction_enrichments o
WHERE o.tenant_id=:tenant AND COALESCE(o.canonical_transaction_id,o.transaction_id)=:target
 AND COALESCE(o.canonical_revision,o.source_revision)=:revision
 AND o.route_revision=(SELECT max(r.revision) FROM app.provider_route_revisions r
  WHERE r.tenant_id=o.tenant_id AND r.account_id=o.account_id)
ORDER BY o.result_revision DESC,o.recorded_at DESC,o.id DESC LIMIT 1
"""


@measured("quality")
async def evaluate(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    request: Request,
    policy: Policy,
    *,
    trusted_history: bool = False,
) -> QualityReport:
    """No provider I/O, schedule, cache, money aggregate or financial mutation."""
    if type(trusted_history) is not bool:
        raise ValueError("Invalid internal history mode")
    finance.check_scope(context, scope)
    fresh = await resolve_scope(
        context, scope.mode, list(scope.workspace_ids) if scope.workspace_ids else None
    )
    if fresh.workspace_ids != scope.workspace_ids:
        raise FinancialAccessDenied("Quality scope unavailable")
    params: dict[str, object] = {
        "tenant": context.scope.tenant_id,
        "workspaces": list(scope.workspace_ids),
    }
    try:
        rows = (await context.session.execute(text(ACCOUNTS), params)).mappings().all()
        account_overflow = len(rows) > MAX_ACCOUNTS
        selected = rows[:MAX_ACCOUNTS]
        ids = [r["id"] for r in selected]
        if ids:
            await context.session.execute(
                text("SELECT app.quality_lock(CAST(:accounts AS uuid[]))"), {"accounts": ids}
            )
            # Re-read under the locked authorization/identity roots. Never use
            # pre-lock timestamps/metadata after a concurrent source change.
            rows = (await context.session.execute(text(ACCOUNTS), params)).mappings().all()
            if [r["id"] for r in rows[:MAX_ACCOUNTS]] != ids or (
                len(rows) > MAX_ACCOUNTS
            ) != account_overflow:
                raise FinancialConflict("Quality inputs changed; reevaluate")
            selected = rows[:MAX_ACCOUNTS]
            records = (
                (
                    await context.session.execute(
                        text(RECORDS),
                        {**params, "accounts": ids, "start": request.start, "end": request.end},
                    )
                )
                .mappings()
                .all()
            )
        else:
            records = []
        record_overflow = len(records) > MAX_RECORDS
        flags: dict[UUID, list[RecordEvidence]] = {key: [] for key in ids}
        local_times: dict[UUID, list[datetime]] = {key: [] for key in ids}
        days: dict[UUID, list[date]] = {key: [] for key in ids}
        enrichment_times: dict[UUID, list[datetime]] = {key: [] for key in ids}
        received_times: dict[UUID, list[datetime]] = {key: [] for key in ids}
        for row in records[:MAX_RECORDS]:
            if (
                row["status"] != "posted"
                or not request.start <= row["transaction_date"] <= request.end
            ):
                continue
            purpose_raw = await attribution.snapshot(context, row["id"])
            category_raw = None
            try:
                async with context.session.begin_nested():
                    category_raw = await taxonomy.snapshot(context, row["id"])
            except DBAPIError as error:
                if getattr(error.orig, "sqlstate", None) != "42501":
                    raise
                # Accepted enrichment-history authority can be unavailable while
                # local bank/source consent remains valid. Do not bypass it or
                # erase stored facts; this dimension is explicitly unknown.
            # The snapshot's accepted enrichment-history check locks every
            # included source and the route. Status/timestamps require that
            # authority too; direct table RLS alone is not sufficient.
            enrichment = None
            if category_raw is not None:
                enrichment = (
                    (
                        await context.session.execute(
                            text(ENRICHMENT),
                            {
                                "tenant": context.scope.tenant_id,
                                "target": row["id"],
                                "revision": row["source_revision"],
                            },
                        )
                    )
                    .mappings()
                    .one_or_none()
                )
            if any(
                purpose_raw[key] != row[key]
                for key in ("source_revision", "classification_revision", "allocation_revision")
            ) or (
                category_raw is not None
                and any(
                    category_raw[key] != row[key]
                    for key in ("source_revision", "classification_revision")
                )
            ):
                raise FinancialConflict("Quality inputs changed; reevaluate")
            category = project_category(category_raw) if category_raw is not None else None
            purpose = assess_attribution(
                purpose_raw,
                category.category_code
                if category is not None and not category.needs_review
                else "uncategorized",
            )
            categorized = (
                category.category_code != "uncategorized" and not category.needs_review
                if category is not None
                else None
            )
            flags[row["account_id"]].append(
                RecordEvidence(
                    categorized=categorized,
                    category_suggested=category.state == "suggested"
                    if category is not None
                    else None,
                    enrichment_observed=enrichment["status"] in {"partial", "complete"}
                    if enrichment is not None
                    else None,
                    # P1-15 explicitly records upstream alignment as unknown.
                    enrichment_aligned=None,
                    attributed=purpose.confirmed
                    and not purpose.needs_review
                    and purpose.purpose != "unknown",
                    allocated=row["allocation_state"] == "finalized",
                )
            )
            local_times[row["account_id"]].append(row["recorded_at"])
            days[row["account_id"]].append(row["transaction_date"])
            for name, target in (
                ("enrichment_observed_at", enrichment_times),
                ("enrichment_received_at", received_times),
            ):
                if enrichment is not None:
                    value = enrichment[
                        "observed_at" if name == "enrichment_observed_at" else "retrieved_at"
                    ]
                    if value is not None:
                        target[row["account_id"]].append(value)
        observations = []
        grouped: dict[tuple[str, int], tuple[list[AccountEvidence], list[RecordEvidence]]] = {}
        for row in selected:
            key = row["id"]
            trusted = (
                row["timestamp_source"] == "provider_record"
                and row["timestamp_precision"] == "instant"
            ) or (row["provider"] == "mock" and row["binding_id"] is None)
            evidence = AccountEvidence(
                row["currency"],
                row["currency_exponent"],
                row["balance_present"],
                row["observed_at"],
                trusted,
                source_synced_at=None,
                local_ingestion_at=max(local_times[key], default=None),
                last_transaction_date=max(days[key], default=None),
                balance_kind="cash"
                if row["account_type"] in {"checking", "savings"}
                else "debt"
                if row["account_type"] in {"credit_card", "loan"}
                else "other",
                available_cash_present=row["available_known"]
                and row["account_type"] in {"checking", "savings"},
                # Unbound source_readiness ranges/local run completion cannot
                # prove provider history coverage or a bank sync timestamp.
                connection_state=row["control"]
                if row["control"] != "enabled"
                else "authorization_" + row["upstream_authorization"]
                if row["upstream_authorization"] in {"expired", "revoked"}
                else row["connectivity"],
            )
            if trusted_history:
                # Fixed private SQL derives actual current Owner/source authority.
                # This internal opt-in accepts no caller-supplied proof fields.
                from fincopilot_api.analytics_history import current

                evidence = (await current(context, key)).apply(evidence)
            observations.append(
                AccountObservation(
                    key,
                    evidence,
                    max(enrichment_times[key], default=None),
                    max(received_times[key], default=None),
                    row["sync_state"] or "unknown",
                )
            )
            group = grouped.setdefault((evidence.currency, evidence.exponent), ([], []))
            group[0].append(evidence)
            group[1].extend(flags[key])
        groups = tuple(
            assess(
                tuple(a),
                tuple(t),
                request,
                policy,
                truncated=account_overflow
                or (record_overflow and request.capability != "account_overview"),
            )
            for _, (a, t) in sorted(grouped.items())
        )
        status: Status = (
            "not_ready"
            if not groups or any(g.status == "not_ready" for g in groups)
            else "unknown"
            if any(g.status == "unknown" for g in groups)
            else "ready_with_warnings"
            if len(groups) > 1 or any(g.status == "ready_with_warnings" for g in groups)
            else "ready"
        )
        warnings = tuple(["separate_currency_groups"] if len(groups) > 1 else [])
        # Require the same live context at return; this is evidence, not a grant
        # that a caller may reuse after revocation or transaction completion.
        context.require_scope(scope.tenant)
        return QualityReport(
            context.scope.tenant_id,
            request.capability,
            request.purpose,
            status,
            tuple(observations),
            groups,
            account_overflow,
            record_overflow,
            request.evaluated_at,
            warnings,
        )
    except DBAPIError as error:
        if getattr(error.orig, "sqlstate", None) == "42501":
            raise FinancialAccessDenied("Quality scope unavailable") from None
        raise
