"""Operator-only phases around a real dump/restore of a nonce-owned test DB.

The host harness runs PostgreSQL tools; this unprivileged container retains its
private suppression authority outside that dump. No live target or user path is
accepted. This verifies recovery, not hosted OIDC (covered by browser tests).
"""

import asyncio
import json
import os
import re
import secrets
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import httpx2 as httpx
from fincopilot_api import (
    finance,
    insight_rules,
    planning_inputs,
    privacy,
    recurring_series,
    staff_authority,
)
from fincopilot_api.analytics_scope import AnalyticsQuery, select_owner
from fincopilot_api.app import create_app
from fincopilot_api.balance_analytics import ReportingCalendar
from fincopilot_api.database import create_database, session_scope
from fincopilot_api.identity import Principal, principal_for_identity
from fincopilot_api.privacy_lifecycle import authority_ready, replay_authority
from fincopilot_api.privacy_storage import SuppressionIntent, SuppressionJournal, load_control
from fincopilot_api.privacy_worker_guard import install_worker_guard
from fincopilot_api.settings import load_migration_settings, load_settings
from fincopilot_api.tenancy import verified_tenant_transaction
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.worker.privacy import PrivacyHint, execute_hint
from fincopilot_api.worker.store import TransientFailure, database
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_api.workspaces import WorkspaceCreate, create_workspace
from fincopilot_financial_domain.metric_readiness import ClockRule, MetricProfile, MetricRule
from fincopilot_financial_domain.models import (
    AccountInput,
    BalanceInput,
    ClassificationInput,
    SourceFacts,
)
from fincopilot_financial_domain.money import Money
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker

ROOT = Path("/tmp/privacy-restore")
CONTROL = ROOT / "control.json"
STATE = ROOT / "state.json"


def operator(target):
    settings = load_migration_settings()
    url = make_url(settings.migration_database_url.get_secret_value())
    assert url.host == "postgres" and url.database == "fincopilot_demo"
    assert target in {"fincopilot_demo", "fincopilot_privacy_erased"}
    engine = create_engine(url.set(database=target), hide_parameters=True)
    with engine.connect() as connection:
        assert tuple(
            connection.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            ).one()
        ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
    return engine


def app_settings(target):
    assert target == "fincopilot_demo"
    settings = load_settings()
    url = make_url(settings.database_url.get_secret_value())
    assert url.host == "postgres" and url.database == "fincopilot_demo"
    return settings.model_copy(update={"privacy_control_file": CONTROL})


async def prepare(engine):
    ROOT.mkdir(mode=0o700)
    for name in ("journal", "operator"):
        (ROOT / name).mkdir(mode=0o700)
    CONTROL.write_text(
        json.dumps(
            {
                "instance_id": load_settings().instance_id,
                "artifact_key": secrets.token_hex(32),
                "journal_key": secrets.token_hex(32),
                "journal_path": str(ROOT / "journal" / "intents"),
                "head_path": str(ROOT / "operator" / "head"),
                "proof_seconds": 300,
                "artifact_seconds": 3600,
                "chunk_bytes": 8192,
                "max_artifact_bytes": 20000000,
            }
        )
    )
    CONTROL.chmod(0o600)
    journal = SuppressionJournal(load_control(CONTROL))
    journal.initialize_for_operator()
    with engine.connect() as db:
        assert db.scalar(text("SELECT seq FROM app.privacy_authority")) == 0
    db_engine = create_database(app_settings("fincopilot_demo"))
    factory = async_sessionmaker(
        db_engine, expire_on_commit=False, info={"privacy_control_file": CONTROL}
    )
    try:
        async with session_scope(factory) as session:
            owner = await principal_for_identity(
                session, load_settings().oidc_issuer, "privacy-restore-" + uuid4().hex, None
            )
        tenant, namespace, principal = uuid4(), uuid4(), uuid4()
        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO app.tenants(id,slug,display_name) VALUES(:id,:slug,'Synthetic restore')"
                ),
                {"id": tenant, "slug": "restore-" + tenant.hex},
            )
            db.execute(
                text(
                    "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES(:tenant,:user,'tenant_user')"
                ),
                {"tenant": tenant, "user": owner.id},
            )
            db.execute(
                text(
                    "INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref) VALUES(:id,:tenant,'mock','synthetic','privacy_restore')"
                ),
                {"id": namespace, "tenant": tenant},
            )
            db.execute(
                text(
                    "INSERT INTO worker.principals(id,tenant_id,db_role) VALUES(:id,:tenant,'fincopilot_worker')"
                ),
                {"id": principal, "tenant": tenant},
            )
            db.execute(
                text(
                    "INSERT INTO app.privacy_workers(tenant_id,principal_id,enabled) VALUES(:tenant,:id,true)"
                ),
                {"id": principal, "tenant": tenant},
            )
        records = []
        for ordinal in range(2):
            async with verified_tenant_transaction(factory, owner, tenant) as context:
                workspace = await create_workspace(
                    context, WorkspaceCreate(name="Synthetic restore", type="personal")
                )
                consent = await privacy.grant(
                    context, workspace.id, "financial_data", privacy.POLICY_VERSION
                )
                scope = await resolve_scope(context, "workspace", [workspace.id])
                connection = await finance.create_connection(
                    context, scope, workspace.id, f"restore-{ordinal}", namespace_id=namespace
                )
                account = await finance.create_account(
                    context,
                    scope,
                    workspace.id,
                    connection.id,
                    AccountInput(
                        "restore",
                        "Synthetic restore",
                        "USD",
                        2,
                        account_type="checking",
                        ownership="individual",
                        usage="personal",
                    ),
                )
                transaction = await finance.import_transaction(
                    context,
                    scope,
                    account.id,
                    "restore",
                    SourceFacts(
                        Money(-9007199254740993 - ordinal, "USD", 2),
                        "debit_negative",
                        date(2026, 12, 1),
                    ),
                )
                # Actual read-only derived state and explicit review are captured
                # in the same protected dump; no fabricated persistence rows.
                for month in (8, 9, 10):
                    recurring = await finance.import_transaction(
                        context,
                        scope,
                        account.id,
                        f"restore-recurring-{month}",
                        SourceFacts(
                            Money(-1599, "USD", 2),
                            "debit_negative",
                            date(2026, month, 15),
                            merchant_name="Synthetic restored subscription",
                        ),
                    )
                    await finance.classify(
                        context,
                        scope,
                        recurring.id,
                        recurring.source_revision,
                        recurring.classification_revision,
                        ClassificationInput(economic_type="expense"),
                    )
                selection = await select_owner(
                    context,
                    AnalyticsQuery(
                        view="personal",
                        workspace_ids=(workspace.id,),
                        account_ids=(account.id,),
                        start=date(2026, 8, 1),
                        end_exclusive=date(2026, 11, 1),
                    ),
                )
                detected = await recurring_series.refresh(
                    context,
                    selection,
                    datetime(2026, 11, 1, 12, tzinfo=timezone.utc),
                    reporting_date=date(2026, 11, 1),
                )
                assert len(detected.items) == 1
                candidate = detected.items[0]
                reviewed = await recurring_series.review(
                    context,
                    selection,
                    candidate.id,
                    recurring_series.SeriesReview(
                        expected_revision=candidate.revision,
                        evidence_revision=candidate.current_evidence_revision,
                        request_id=uuid4(),
                        state="confirmed",
                        amount_minor="1701",
                    ),
                )
                assert reviewed.state == "confirmed" and reviewed.override["amount_minor"] == "1701"
                # New first-consumer planning/insight state uses actual Owner
                # services. Unknown source history stays unknown; no fake profile.
                plan_data = planning_inputs.PlanInput.model_validate(
                    {
                        "workspace_id": workspace.id,
                        "account_ids": [account.id],
                        "currency": "USD",
                        "currency_exponent": 2,
                        "start": "2026-11-01",
                        "end_exclusive": "2026-11-30",
                        "reserves": [
                            {
                                "id": uuid4(),
                                "amount": {
                                    "amount_minor": "50000",
                                    "currency": "USD",
                                    "currency_exponent": 2,
                                },
                                "mode": "minimum_floor",
                                "covers": [],
                                "purpose": "emergency",
                            }
                        ],
                        "coverage": {
                            "accounts": True,
                            "obligations": True,
                            "essential_spending": True,
                        },
                    }
                )
                plan_proof = await planning_inputs.scope_revision(context, selection, plan_data)
                plan = await planning_inputs.put_plan(
                    context,
                    selection,
                    plan_data,
                    planning_inputs.PlanDecision(
                        id=uuid4(),
                        expected_revision=0,
                        request_id=uuid4(),
                        evidence_revision=plan_proof,
                    ),
                )
                planned = await planning_inputs.put_occurrence(
                    context,
                    selection,
                    plan.id,
                    planning_inputs.OccurrenceInput.model_validate(
                        {
                            "id": uuid4(),
                            "account_id": account.id,
                            "kind": "bill",
                            "amount": {
                                "minimum": {
                                    "amount_minor": "1701",
                                    "currency": "USD",
                                    "currency_exponent": 2,
                                },
                                "maximum": {
                                    "amount_minor": "1701",
                                    "currency": "USD",
                                    "currency_exponent": 2,
                                },
                            },
                            "due": {"start": "2026-11-15", "end": "2026-11-15"},
                            "state": "confirmed",
                            "origin": "recurring",
                            "series_id": reviewed.id,
                        }
                    ),
                    planning_inputs.WriteDecision(
                        expected_revision=0,
                        request_id=uuid4(),
                        evidence_revision=await planning_inputs.scope_revision(
                            context, selection, plan_data
                        ),
                    ),
                )
                await finance.record_balance(
                    context,
                    scope,
                    account.id,
                    "restore-liquidity-cash",
                    BalanceInput(
                        Money(50000, "USD", 2),
                        Money(50000, "USD", 2),
                        observed_at=datetime(2026, 11, 1, 12, tzinfo=timezone.utc),
                    ),
                )
                cash_profile = MetricProfile(
                    "restore-synthetic-cash",
                    "v1",
                    (
                        MetricRule(
                            "safe_to_spend_estimate",
                            balance=ClockRule(
                                timedelta(hours=2), frozenset({"mock_balance_observation_v1"})
                            ),
                        ),
                    ),
                )
                actual_insights = await insight_rules.refresh(
                    context,
                    selection,
                    datetime(2026, 11, 1, 12, tzinfo=timezone.utc),
                    reporting_date=date(2026, 11, 1),
                    plan_id=plan.id,
                    profile=cash_profile,
                    liquidity_calendar=ReportingCalendar(
                        "restore-utc-v1", timezone.utc, (workspace.id,)
                    ),
                )
                assert {value.rule_id for value in actual_insights.items} == {
                    "data_quality_issue",
                    "upcoming_confirmed_commitment",
                    "potential_cash_shortfall",
                }
                cash_insight = next(
                    value
                    for value in actual_insights.items
                    if value.rule_id == "potential_cash_shortfall"
                )
                assert cash_insight.content["facts"]["reserve_shortfall_minor"] == "1701"
                assert cash_insight.content["facts"]["nominal_cash_shortfall_minor"] == "0"
                dismissed = await insight_rules.dismiss(
                    context,
                    selection,
                    cash_insight.id,
                    insight_rules.InsightDismiss(
                        expected_revision=cash_insight.revision,
                        evidence_revision=cash_insight.current_evidence_revision,
                        request_id=uuid4(),
                    ),
                )
                assert dismissed.state == "dismissed"
                for action in ("helpful", "reviewed"):
                    dismissed = await insight_rules.feedback(
                        context,
                        selection,
                        dismissed.id,
                        insight_rules.InsightFeedback(
                            expected_revision=dismissed.revision,
                            evidence_revision=dismissed.current_evidence_revision,
                            request_id=uuid4(),
                            action=action,
                        ),
                    )
                assert dismissed.state == "dismissed"
                assert dismissed.feedback == "helpful" and dismissed.reviewed
                assert planned.id is not None
                records.append(
                    {
                        "workspace": str(workspace.id),
                        "consent": str(consent.id),
                        "transaction": str(transaction.id),
                        "recurring_series": str(reviewed.id),
                        "planning_plan": str(plan.id),
                        "planning_occurrence": str(planned.id),
                        "insights": [str(item.id) for item in actual_insights.items],
                        "dismissed_insight": str(dismissed.id),
                    }
                )
        # Actual customer-owned human-review facts enter the protected dump.
        # They must never be restored as usable staff consent.
        async with verified_tenant_transaction(factory, owner, tenant) as context:
            document = await staff_authority.document(context)
            agreement = await staff_authority.agreement(
                context,
                staff_authority.AgreementDecision(
                    workspace_ids=tuple(UUID(record["workspace"]) for record in records),
                    expected_revision=0,
                    action="accept",
                    document_id=document.document_id,
                    document_version=document.document_version,
                    document_digest=document.document_digest,
                    start=date(2026, 12, 1),
                    end_exclusive=date(2027, 1, 1),
                    fields=("date", "amount_minor", "currency", "currency_exponent"),
                    later_sources=True,
                    request_id=uuid4(),
                ),
            )
            rights = await staff_authority.source_rights(
                context,
                staff_authority.SourceRightsDecision(
                    workspace_ids=agreement.workspace_ids,
                    expected_revision=0,
                    active=True,
                    start=date(2026, 12, 1),
                    end_exclusive=date(2027, 1, 1),
                    request_id=uuid4(),
                ),
            )
            assert agreement.state == "accepted" and rights.active
        STATE.write_text(
            json.dumps(
                {
                    "tenant": str(tenant),
                    "actor": str(owner.id),
                    "principal": str(principal),
                    "delete": str(uuid4()),
                    "records": records,
                }
            )
        )
        STATE.chmod(0o600)
    finally:
        await db_engine.dispose()


def worker(state, target):
    assert target == "fincopilot_demo"
    raw = os.environ["FINCOPILOT_SCENARIO_WORKER_DATABASE_URL"]
    url = make_url(raw)
    assert url.host == "postgres" and url.database == "fincopilot_demo"
    return WorkerConfig(
        "amqp://fincopilot:" + secrets.token_hex(32) + "@localhost:5672/fincopilot_demo",
        raw,
        UUID(state["principal"]),
        load_settings().instance_id,
    )


async def erase(state, target, engine):
    db_engine = create_database(app_settings(target))
    factory = async_sessionmaker(
        db_engine, expire_on_commit=False, info={"privacy_control_file": CONTROL}
    )
    owner = Principal(id=UUID(state["actor"]), email=None)
    try:
        async with verified_tenant_transaction(factory, owner, UUID(state["tenant"])) as context:
            raw = await context.session.scalar(
                text("SELECT app.privacy_claim(:tenant,:job,:claim)"),
                {"tenant": UUID(state["tenant"]), "job": UUID(state["delete"]), "claim": uuid4()},
            )
        hint = PrivacyHint.model_validate({"version": 1, **raw})
        config = worker(state, target)
        for _ in range(400):
            result = await asyncio.to_thread(execute_hint, config, CONTROL, hint)
            if result not in {"continue", "duplicate"}:
                break
        assert result == "waiting_backup"
        with engine.connect() as db:
            for table in ("recurring_series", "recurring_history", "recurring_requests"):
                column = "id" if table == "recurring_series" else "series_id"
                assert (
                    db.scalar(
                        text(f"SELECT count(*) FROM app.{table} WHERE {column}=:id"),
                        {"id": UUID(state["records"][0]["recurring_series"])},
                    )
                    == 0
                )
            erased_plan = UUID(state["records"][0]["planning_plan"])
            retained_plan = UUID(state["records"][1]["planning_plan"])
            for table in (
                "planning_plans",
                "planning_occurrences",
                "planning_revisions",
                "planning_requests",
            ):
                column = "id" if table == "planning_plans" else "plan_id"
                assert (
                    db.scalar(
                        text(f"SELECT count(*) FROM app.{table} WHERE {column}=:id"),
                        {"id": erased_plan},
                    )
                    == 0
                )
                assert (
                    db.scalar(
                        text(f"SELECT count(*) FROM app.{table} WHERE {column}=:id"),
                        {"id": retained_plan},
                    )
                    > 0
                )
            for record, expected in ((state["records"][0], 0), (state["records"][1], 1)):
                for identity in record["insights"]:
                    for table in ("insights", "insight_history"):
                        column = "id" if table == "insights" else "insight_id"
                        count = db.scalar(
                            text(f"SELECT count(*) FROM app.{table} WHERE {column}=:id"),
                            {"id": UUID(identity)},
                        )
                        assert count == 0 if expected == 0 else count > 0
                    receipts = db.scalar(
                        text("SELECT count(*) FROM app.insight_requests WHERE insight_id=:id"),
                        {"id": UUID(identity)},
                    )
                    assert receipts == (
                        3 if expected == 1 and identity == record["dismissed_insight"] else 0
                    )
            retained_feedback = db.execute(
                text("SELECT state,feedback,reviewed FROM app.insights WHERE id=:id"),
                {"id": UUID(state["records"][1]["dismissed_insight"])},
            ).one()
            assert tuple(retained_feedback) == ("dismissed", "helpful", True)
            assert (
                db.scalar(
                    text("SELECT state FROM app.recurring_series WHERE id=:id"),
                    {"id": UUID(state["records"][1]["recurring_series"])},
                )
                == "confirmed"
            )
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.transactions WHERE source_workspace_id=:id"),
                    {"id": UUID(state["records"][0]["workspace"])},
                )
                == 0
            )
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.transactions WHERE id=:id"),
                    {"id": UUID(state["records"][1]["transaction"])},
                )
                == 1
            )
            assert (
                db.scalar(
                    text("SELECT backup_state FROM app.privacy_jobs WHERE id=:id"),
                    {"id": UUID(state["delete"])},
                )
                == "manual_action"
            )
    finally:
        await db_engine.dispose()


async def suppress(engine):
    state = json.loads(STATE.read_text())
    db_engine = create_database(app_settings("fincopilot_demo"))
    factory = async_sessionmaker(
        db_engine, expire_on_commit=False, info={"privacy_control_file": CONTROL}
    )
    try:
        async with verified_tenant_transaction(
            factory, Principal(id=UUID(state["actor"]), email=None), UUID(state["tenant"])
        ) as context:
            document = await staff_authority.document(context)
            await staff_authority.agreement(
                context,
                staff_authority.AgreementDecision(
                    workspace_ids=tuple(UUID(record["workspace"]) for record in state["records"]),
                    expected_revision=1,
                    action="withdraw",
                    document_id=document.document_id,
                    document_version=document.document_version,
                    document_digest=document.document_digest,
                    start=date(2026, 12, 1),
                    end_exclusive=date(2027, 1, 1),
                    fields=("date", "amount_minor", "currency", "currency_exponent"),
                    later_sources=True,
                    request_id=uuid4(),
                ),
            )
            await privacy.revoke(context, UUID(state["records"][0]["consent"]))
    finally:
        await db_engine.dispose()
    control = load_control(CONTROL)
    SuppressionJournal(control).append(
        SuppressionIntent(
            operation_id=UUID(state["delete"]),
            tenant_id=UUID(state["tenant"]),
            actor_id=UUID(state["actor"]),
            workspace_id=UUID(state["records"][0]["workspace"]),
            kind="delete",
            consent_id=None,
        )
    )
    assert await asyncio.to_thread(replay_authority, engine, control) == 2
    await erase(state, "fincopilot_demo", engine)


async def verify(engine):
    state = json.loads(STATE.read_text())
    erased = operator("fincopilot_privacy_erased")
    try:
        with erased.connect() as connection:
            assert (
                connection.scalar(
                    text("SELECT count(*) FROM app.transactions WHERE id=:id"),
                    {"id": UUID(state["records"][0]["transaction"])},
                )
                == 0
            )
            assert (
                connection.scalar(
                    text("SELECT count(*) FROM app.transactions WHERE id=:id"),
                    {"id": UUID(state["records"][1]["transaction"])},
                )
                == 1
            )
    finally:
        erased.dispose()
    settings = app_settings("fincopilot_demo")
    db_engine = create_database(settings)
    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    try:
        with engine.connect() as db:
            for record in state["records"]:
                assert (
                    db.scalar(
                        text(
                            "SELECT override->>'amount_minor' FROM app.recurring_series WHERE id=:id"
                        ),
                        {"id": UUID(record["recurring_series"])},
                    )
                    == "1701"
                )
            for record in state["records"]:
                assert (
                    db.scalar(
                        text("SELECT count(*) FROM app.planning_plans WHERE id=:id"),
                        {"id": UUID(record["planning_plan"])},
                    )
                    == 1
                )
                assert (
                    db.scalar(
                        text("SELECT count(*) FROM app.planning_occurrences WHERE id=:id"),
                        {"id": UUID(record["planning_occurrence"])},
                    )
                    == 1
                )
                assert (
                    db.scalar(
                        text("SELECT count(*) FROM app.planning_revisions WHERE plan_id=:id"),
                        {"id": UUID(record["planning_plan"])},
                    )
                    >= 2
                )
                for identity in record["insights"]:
                    assert (
                        db.scalar(
                            text("SELECT count(*) FROM app.insights WHERE id=:id"),
                            {"id": UUID(identity)},
                        )
                        == 1
                    )
                    assert (
                        db.scalar(
                            text("SELECT count(*) FROM app.insight_history WHERE insight_id=:id"),
                            {"id": UUID(identity)},
                        )
                        >= 1
                    )
                saved_feedback = db.execute(
                    text("SELECT state,feedback,reviewed FROM app.insights WHERE id=:id"),
                    {"id": UUID(record["dismissed_insight"])},
                ).one()
                assert tuple(saved_feedback) == ("dismissed", "helpful", True)
            assert db.scalar(text("SELECT seq FROM app.privacy_authority")) == 0
            assert (
                db.scalar(
                    text("SELECT state FROM app.staff_analysis_agreements WHERE tenant_id=:tenant"),
                    {"tenant": UUID(state["tenant"])},
                )
                == "accepted"
            )
            assert (
                db.scalar(
                    text(
                        "SELECT active FROM app.staff_analysis_source_rights WHERE tenant_id=:tenant"
                    ),
                    {"tenant": UUID(state["tenant"])},
                )
                is True
            )
            assert (
                db.scalar(
                    text("SELECT revoked_at IS NULL FROM app.consents WHERE id=:id"),
                    {"id": UUID(state["records"][0]["consent"])},
                )
                is True
            )
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.transactions WHERE id=:id"),
                    {"id": UUID(state["records"][0]["transaction"])},
                )
                == 1
            )
        assert not await authority_ready(settings, factory)
        app = create_app(settings)
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url=settings.app_origin
            ) as client:
                assert (await client.get("/api/v1/accounts")).status_code == 503
                assert (await client.get("/api/v1/meta")).status_code == 200
        guarded = database(worker(state, "fincopilot_demo"))
        try:
            install_worker_guard(guarded, CONTROL, settings.instance_id)
            try:
                with guarded.begin() as connection:
                    connection.execute(text("SELECT 1"))
            except TransientFailure:
                pass
            else:
                raise AssertionError("Old restored authority admitted a worker")
        finally:
            guarded.dispose()
        assert await asyncio.to_thread(replay_authority, engine, load_control(CONTROL)) == 2
        with engine.connect() as db:
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM app.staff_analysis_agreements WHERE state='accepted'"
                    )
                )
                == 0
            )
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.staff_analysis_source_rights WHERE active")
                )
                == 0
            )
            assert (
                db.scalar(text("SELECT count(*) FROM app.staff_analysis_delegations WHERE active"))
                == 0
            )
        assert await authority_ready(settings, factory)
        await erase(state, "fincopilot_demo", engine)
        # A new real decision for the retained workspace is also quarantined by
        # recovery when the external head already matches (no missing intents).
        async with verified_tenant_transaction(
            factory, Principal(id=UUID(state["actor"]), email=None), UUID(state["tenant"])
        ) as context:
            document = await staff_authority.document(context)
            current = await staff_authority.current_authority(context)
            assert current.agreement is not None and current.source_rights is not None
            assert current.agreement.state == "quarantined"
            assert current.agreement.workspace_ids == (UUID(state["records"][1]["workspace"]),)
            assert current.source_rights.workspace_ids == current.agreement.workspace_ids
            assert current.source_rights.active is False
            fresh = await staff_authority.agreement(
                context,
                staff_authority.AgreementDecision(
                    workspace_ids=(UUID(state["records"][1]["workspace"]),),
                    expected_revision=current.agreement.revision,
                    action="accept",
                    document_id=document.document_id,
                    document_version=document.document_version,
                    document_digest=document.document_digest,
                    start=date(2026, 12, 1),
                    end_exclusive=date(2027, 1, 1),
                    fields=("date", "amount_minor", "currency", "currency_exponent"),
                    later_sources=True,
                    request_id=uuid4(),
                ),
            )
            rights = await staff_authority.source_rights(
                context,
                staff_authority.SourceRightsDecision(
                    workspace_ids=fresh.workspace_ids,
                    expected_revision=current.source_rights.revision,
                    active=True,
                    start=date(2026, 12, 1),
                    end_exclusive=date(2027, 1, 1),
                    request_id=uuid4(),
                ),
            )
            assert fresh.state == "accepted" and rights.active
        with engine.connect() as db:
            assert db.scalar(text("SELECT seq FROM app.privacy_authority")) == 2
        # Same-head replay cannot keep live staff authority or recreate erasure.
        assert await asyncio.to_thread(replay_authority, engine, load_control(CONTROL)) == 2
        with engine.connect() as db:
            assert (
                db.scalar(
                    text("SELECT state FROM app.staff_analysis_agreements WHERE tenant_id=:tenant"),
                    {"tenant": UUID(state["tenant"])},
                )
                == "quarantined"
            )
            assert (
                db.scalar(
                    text(
                        "SELECT active FROM app.staff_analysis_source_rights WHERE tenant_id=:tenant"
                    ),
                    {"tenant": UUID(state["tenant"])},
                )
                is False
            )
    finally:
        await db_engine.dispose()


async def main(stage):
    assert stage in {"prepare", "suppress", "verify"}
    engine = operator("fincopilot_demo")
    try:
        await {"prepare": prepare, "suppress": suppress, "verify": verify}[stage](engine)
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv[1]))
        print("PASS isolated privacy restore phase=" + sys.argv[1])
    except Exception as error:
        trace = error.__traceback__
        while trace is not None and trace.tb_next is not None:
            trace = trace.tb_next
        code = getattr(getattr(error, "orig", None), "sqlstate", None)
        if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9]{5}", code):
            code = None
        print(
            json.dumps(
                {
                    "event": "privacy_restore_check_failed",
                    "stage": sys.argv[1]
                    if sys.argv[1] in {"prepare", "suppress", "verify"}
                    else "invalid",
                    "class": type(error).__name__,
                    "sqlstate": code,
                    "function": trace.tb_frame.f_code.co_name if trace else None,
                    "line": trace.tb_lineno if trace else None,
                }
            ),
            file=sys.stderr,
        )
        raise SystemExit(
            "Privacy restore verification failed; private diagnostics suppressed"
        ) from None
