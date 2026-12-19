"""Actual dedicated-role analytics authority and canonical synthetic job effects."""

import json
import os
import re
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_job_authority as authority
from fincopilot_api import analytics_read_context as readers
from fincopilot_api import finance, financial_history, insight_rules, privacy, recurring_series
from fincopilot_api.analytics_job_runner import AnalyticsJobPolicy, run_job
from fincopilot_api.analytics_scope import AnalyticsQuery, select_owner
from fincopilot_api.migrations.versions import p221_0048_analytics_job_authority as job_sql
from fincopilot_api.migrations.versions import p221_0049_analytics_collectors as collector_sql
from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.providers.mock import MockDataset
from fincopilot_api.settings import load_settings
from fincopilot_api.tenancy import TenantAccessDenied
from fincopilot_api.worker.analytics import (
    AnalyticsJobHint,
    AnalyticsWorkerConfig,
    execute_hint_async,
    reconcile_and_publish,
)
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from fincopilot_financial_domain.models import BalanceInput, SourceFacts
from fincopilot_financial_domain.money import Money
from sqlalchemy import event, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_analytics_races import run_fenced_read
from test_analytics_rebuild import verify_target
from test_contribution_batches import bank_digest
from test_economic_contributions import contribution_ledger as contribution_ledger
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import imported
from test_finance import ledger as ledger
from test_initial_sync import execute_page, start
from test_insight_rules import POLICY, dismiss, of_rule
from test_insight_rules import insight_ledger as insight_ledger
from test_planning_inputs import make_plan, occurrence_data, plan_data, put_occurrence
from test_planning_inputs import planning_ledger as planning_ledger
from test_privacy import clear_financial_consent
from test_privacy_lifecycle import action_for, finish, request_job
from test_privacy_lifecycle import claim as privacy_claim
from test_privacy_lifecycle import lifecycle_http as lifecycle_http
from test_privacy_lifecycle import lifecycle_worker as lifecycle_worker
from test_recurring_series import SOURCE_PROFILE
from test_recurring_series import recurring_ledger as recurring_ledger
from test_recurring_series import review as review_series
from test_spending_analytics import category
from test_transfer_matching import account, manual_type, selection, write

pytestmark = pytest.mark.integration


def current_source():
    """Finite synthetic history, relative to the actual test server's UTC clock."""
    observed = datetime.now(timezone.utc) - timedelta(minutes=1)
    index = observed.year * 12 + observed.month - 1
    months = [date((index - offset) // 12, (index - offset) % 12 + 1, 12) for offset in (3, 2, 1)]
    end = observed.date().replace(day=1)
    return MockDataset(
        tuple(
            ProviderTransaction(
                "cash",
                f"job-price-{position}",
                SourceFacts(
                    Money(-minor, "USD", 2),
                    "debit_negative",
                    day,
                    merchant_name="Synthetic current job utility",
                ),
            )
            for position, (day, minor) in enumerate(zip(months, (6000, 6000, 7500)))
        ),
        months[0].replace(day=1),
        end,
        observed,
    )


JOB_SOURCE = current_source()


def job_policy():
    return AnalyticsJobPolicy(
        profile=SOURCE_PROFILE, rules=POLICY, reporting_date=JOB_SOURCE.end_exclusive
    )


async def acquire_source(ledger, trusted_source):
    source, reader, accounts = trusted_source

    async def acquire():
        hint = await start(ledger, source, kind="historical")
        for _ in range(10):
            if await execute_page(source[1], hint, source[2], reader) == "complete":
                return
        pytest.fail("Finite synthetic analytics source did not finish its bounded pages")

    await acquire()
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        rows = tuple(
            row
            for row in await finance.list_transactions(context, scope, limit=100)
            if row.account_id == accounts["cash"].id
        )
    assert len(rows) == 3
    for row in rows:
        await manual_type(ledger, row, "expense")
        await category(ledger, row, "expenses.utilities")
    await acquire()
    selected = await selection(
        ledger,
        accounts=(accounts["cash"],),
        start=JOB_SOURCE.start,
        end_exclusive=JOB_SOURCE.end_exclusive,
    )
    return selected, rows


@pytest.fixture
async def analytics_service(ledger, migration_engine):
    url = os.environ.get("FINCOPILOT_SCENARIO_ANALYTICS_DATABASE_URL") or os.environ.get(
        "FINCOPILOT_ANALYTICS_DATABASE_URL"
    )
    assert url, "Dedicated analytics test login required; no silent authority-test omission"
    parsed = make_url(url)
    assert parsed.drivername == "postgresql+psycopg" and parsed.username == "fincopilot_analytics"
    assert parsed.database == "fincopilot_demo" and parsed.host in {
        "postgres",
        "localhost",
        "127.0.0.1",
    }
    engine = create_async_engine(
        url,
        hide_parameters=True,
        connect_args={
            "connect_timeout": 2,
            "options": "-c timezone=UTC -c statement_timeout=1500 -c lock_timeout=1000 -c idle_in_transaction_session_timeout=5000",
        },
    )
    factory = async_sessionmaker(engine, expire_on_commit=False)
    principal = uuid4()
    async with factory() as session, session.begin():
        identity = (
            await session.execute(
                text(
                    "SELECT session_user,current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls,rolinherit,pg_has_role(session_user,'fincopilot_app','MEMBER'),pg_has_role(session_user,'fincopilot_migrator','MEMBER') FROM pg_roles WHERE rolname=session_user"
                )
            )
        ).one()
        assert tuple(identity) == (
            "fincopilot_analytics",
            "fincopilot_analytics",
            False,
            False,
            False,
            False,
            False,
            False,
            False,
            False,
        )
    with migration_engine.begin() as db:
        verify_target(db, ledger)
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM worker.analytics_principals WHERE db_role='fincopilot_analytics'"
                )
            )
            == 0
        )
        db.execute(
            text(
                "INSERT INTO worker.analytics_principals(id,db_role) VALUES(:id,'fincopilot_analytics')"
            ),
            {"id": principal},
        )
    try:
        yield SimpleNamespace(factory=factory, principal_id=principal, database_url=url)
    finally:
        await engine.dispose()
        with migration_engine.begin() as db:
            verify_target(db, ledger)
            # The principal belongs only to this nonce-owned fixture. Job/context
            # metadata cascades; source-derived history has its normal teardown.
            db.execute(
                text(
                    "DELETE FROM app.analytics_job_grants WHERE tenant_id=:tenant AND principal_id=:principal"
                ),
                {"tenant": ledger[3].tenant_id, "principal": principal},
            )
            db.execute(
                text("DELETE FROM worker.analytics_principals WHERE id=:principal"),
                {"principal": principal},
            )


def query(ledger):
    return AnalyticsQuery(
        view="personal",
        workspace_ids=(ledger[3].id,),
        account_ids=(ledger[8].id,),
        start=date(2026, 11, 1),
        end_exclusive=date(2026, 12, 1),
        currency="USD",
    )


async def enroll(
    ledger, service, *, chosen=None, key="a" * 64, policy=None, history_start=None, history_end=None
):
    chosen = chosen or query(ledger)
    explicit = {"policy_bounds": policy.enrollment_bounds(chosen)} if policy is not None else {}
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await authority.authorize(
            context,
            principal_id=service.principal_id,
            query=chosen,
            history_start=history_start or chosen.start,
            history_end=history_end or chosen.end_exclusive,
            policy_key=policy.key if policy is not None else key,
            request_id=uuid4(),
            **explicit,
        )


async def attempt(service, enrollment, *, reporting_date=None):
    job = await authority.schedule(
        service.factory,
        service.principal_id,
        enrollment.grant_id,
        uuid4(),
        enrollment.policy_key,
        reporting_date,
    )
    claimed = await authority.claim(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id
    )
    assert claimed.status == "claimed"
    assert (
        claimed.expected_generation == job.expected_generation
        and claimed.evaluated_at == job.evaluated_at
    )
    return job, claimed


def worker_config(service, *, broker=None):
    return AnalyticsWorkerConfig(
        broker or "amqp://fincopilot:" + "a" * 64 + "@127.0.0.1/fincopilot_demo",
        service.database_url,
        service.principal_id,
        load_settings().instance_id,
    )


def hint(service, enrollment, job, claimed):
    return AnalyticsJobHint(
        principal_id=service.principal_id,
        grant_id=enrollment.grant_id,
        job_id=job.job_id,
        claim_id=claimed.claim_id,
    )


def processing_failure(error):
    """Closed failure metadata only; exclude messages, SQL and bound values."""
    diagnostic = {
        "exception": type(error).__name__,
        "chain": [],
        "sqlstate": "unknown",
        "functions": [],
    }
    cause = error
    for _ in range(8):
        if cause is None:
            break
        diagnostic["chain"].append(type(cause).__name__)
        if isinstance(cause, DBAPIError):
            state = getattr(cause.orig, "sqlstate", None)
            if isinstance(state, str) and re.fullmatch(r"[A-Z0-9]{5}", state):
                diagnostic["sqlstate"] = state
            detail = getattr(cause.orig, "diag", None)
            raw_context = getattr(detail, "context", None)
            if isinstance(raw_context, str):
                diagnostic["functions"] = re.findall(
                    r'(?:PL/pgSQL|SQL) function "?([A-Za-z_][A-Za-z0-9_.]{0,100})',
                    raw_context,
                )[:8]
            break
        cause = cause.__context__
    return json.dumps(diagnostic)


_DIAGNOSTIC_FUNCTIONS = frozenset(
    signature.split("(", 1)[0].rsplit(".", 1)[-1]
    for signature in (
        *job_sql.SERVICE_FUNCTIONS,
        *job_sql.PRIVATE_FUNCTIONS,
        *collector_sql.CANONICAL_SIGNATURES,
        *collector_sql.COLLECTOR_SIGNATURES,
        "analytics_job_reconciliation_current",
        "analytics_job_contribution_inputs",
    )
)


def service_sql_error(error_context):
    """Observe every service-engine error without changing SQL or exceptions."""
    try:
        if error_context.engine.url.username != "fincopilot_analytics":
            return
        error = error_context.sqlalchemy_exception or error_context.original_exception
        diagnostic = json.loads(processing_failure(error))
        diagnostic["functions"] = [
            name.rsplit(".", 1)[-1]
            for name in diagnostic["functions"]
            if name.rsplit(".", 1)[-1] in _DIAGNOSTIC_FUNCTIONS
        ]
        # A statement is inspected only to classify fixed function names. Neither
        # it nor its parameters, identifiers, message or connection URL is emitted.
        names = re.findall(r"(?:app|worker)\.([a-z_]+)\s*\(", error_context.statement or "")
        diagnostic["operations"] = sorted(set(names) & _DIAGNOSTIC_FUNCTIONS) or ["unclassified"]
        print("P221_SERVICE_SQL_ERROR " + json.dumps(diagnostic), flush=True)
    except Exception:
        pass  # A diagnostic must never replace the original database failure.


@pytest.fixture(autouse=True)
def service_sql_diagnostic():
    event.listen(Engine, "handle_error", service_sql_error)
    try:
        yield
    finally:
        event.remove(Engine, "handle_error", service_sql_error)


async def committed_insight(context, selected, captured):
    """Verify protected committed evidence without claiming a fresh inference."""
    assert captured.effective_state == "invalidated" and captured.content == {}
    raw = await insight_rules.scalar(
        context,
        "SELECT app.insight_read(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:id)",
        {
            "workspaces": list(selected.query.workspace_ids),
            "accounts": list(selected.account_ids),
            "id": captured.id,
        },
    )
    stored = insight_rules._visible(selected, raw)
    valid = stored.effective_state == "active"
    same_proof = stored.evidence_revision == stored.current_evidence_revision
    assert valid and same_proof, json.dumps(
        {"reason": "committed_capture_proof", "active": valid, "evidence_equal": same_proof}
    )
    return stored


class Captured:
    def __init__(self):
        self.hints = []

    async def publish(self, value):
        self.hints.append(value)


async def test_analytics_login_has_no_unenrolled_source_access_or_human_impersonation(
    ledger, analytics_service
):
    service = analytics_service
    assert await authority.candidates(service.factory, service.principal_id) == ()
    for statement in (
        "SELECT * FROM app.transactions LIMIT 1",
        "SELECT * FROM app.transaction_versions LIMIT 1",
        "SELECT * FROM app.analytics_job_grants LIMIT 1",
        "SELECT * FROM worker.analytics_job_contexts LIMIT 1",
        "SELECT worker.analytics_job_subject_id()",
        "SELECT worker.analytics_job_tenant_id()",
        "SELECT app.privacy_grant(:workspace,'financial_data','phase0-synthetic-v1')",
        "UPDATE app.accounts SET name=name WHERE id=:account",
        "SELECT worker.analytics_job_workspace_kinds(ARRAY[:workspace]::uuid[])",
    ):
        async with service.factory() as session, session.begin():
            await session.execute(
                text(
                    "SELECT set_config('fincopilot.user_id',:owner,true),set_config('fincopilot.tenant_id',:tenant,true)"
                ),
                {"owner": str(ledger[1].id), "tenant": str(ledger[3].tenant_id)},
            )
            with pytest.raises(DBAPIError) as denied:
                await session.execute(
                    text(statement), {"workspace": ledger[3].id, "account": ledger[8].id}
                )
        assert getattr(denied.value.orig, "sqlstate", None) == "42501"


async def test_actual_service_context_is_distinct_scoped_and_expires_after_its_transaction(
    ledger, analytics_service
):
    service = analytics_service
    enrollment = await enroll(ledger, service)
    job, claimed = await attempt(service, enrollment)
    # A direct role caller cannot bypass the service transaction's snapshot
    # contract by opening the same valid job under its default isolation.
    async with service.factory() as raw_session, raw_session.begin():
        assert await raw_session.scalar(text("SHOW transaction_isolation")) == "read committed"
        with pytest.raises(DBAPIError) as isolation_denied:
            await raw_session.scalar(
                text("SELECT worker.analytics_job_open(:principal,:grant,:job,:claim)"),
                {
                    "principal": service.principal_id,
                    "grant": enrollment.grant_id,
                    "job": job.job_id,
                    "claim": claimed.claim_id,
                },
            )
    assert getattr(isolation_denied.value.orig, "sqlstate", None) == "42501"
    async with authority.analytics_job_transaction(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
    ) as context:
        assert await context.session.scalar(text("SHOW transaction_isolation")) == "repeatable read"
        context.require_analytics_scope(context.scope)
        assert (
            context.scope.user_id == ledger[1].id and context.scope.tenant_id == ledger[3].tenant_id
        )
        assert context.executor_principal_id == service.principal_id
        assert context.scope_bounds.query == enrollment.query
        assert context.scope_bounds.evaluated_at == job.evaluated_at
        with pytest.raises(TenantAccessDenied):
            context.require_scope(context.scope)
        raw = await readers.reader_execute(
            context,
            "workspace_kinds",
            text("SELECT synthetic_ignored_human_sql"),
            {"ids": [ledger[3].id]},
        )
        assert tuple(raw.one()) == (ledger[3].id, "personal")
        async with service.factory() as another_session, another_session.begin():
            substitutions = (
                {"scope": replace(context.scope, tenant_id=uuid4())},
                {"session": another_session},
                {
                    "scope_bounds": context.scope_bounds.model_copy(
                        update={"evaluated_at": job.evaluated_at + timedelta(days=1)}
                    )
                },
                {"scope_bounds": context.scope_bounds.model_copy(update={"policy_key": "e" * 64})},
                {
                    "scope_bounds": context.scope_bounds.model_copy(
                        update={
                            "query": context.query.model_copy(
                                update={"account_ids": (ledger[9].id,)}
                            )
                        }
                    )
                },
            )
            for changes in substitutions:
                forged = replace(context, **changes)
                with pytest.raises(FinancialAccessDenied):
                    await readers.reader_execute(
                        forged, "workspace_kinds", text("SELECT 1"), {"ids": [ledger[3].id]}
                    )
                with pytest.raises(TenantAccessDenied):
                    await authority.complete(forged, "e" * 64)
                context.require_analytics_scope(context.scope)
        checked = await readers.reader_execute(
            context, "workspace_kinds", text("SELECT 1"), {"ids": [ledger[3].id]}
        )
        assert tuple(checked.one()) == (ledger[3].id, "personal")
        with pytest.raises(FinancialAccessDenied):
            await readers.reader_execute(context, "unrestricted_raw_sources", text("SELECT 1"), {})
    with pytest.raises(TenantAccessDenied):
        context.require_analytics_scope(context.scope)


@pytest.mark.parametrize("field", ["principal_id", "grant_id", "job_id", "claim_id"])
async def test_actual_service_context_rejects_forged_job_coordinates(
    ledger, analytics_service, field
):
    service = analytics_service
    enrollment = await enroll(ledger, service)
    job, claimed = await attempt(service, enrollment)
    identities = {
        "principal_id": service.principal_id,
        "grant_id": enrollment.grant_id,
        "job_id": job.job_id,
        "claim_id": claimed.claim_id,
    }
    identities[field] = uuid4()
    with pytest.raises(FinancialAccessDenied):
        async with authority.analytics_job_transaction(service.factory, **identities):
            pytest.fail("Forged service coordinates reached a financial reader")


async def test_expired_claim_is_replaced_without_reviving_the_old_service_lifetime(
    ledger, analytics_service, migration_engine
):
    service = analytics_service
    enrollment = await enroll(ledger, service)
    job, claimed = await attempt(service, enrollment)
    same = await authority.claim(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id
    )
    assert same.status == "claimed" and same.claim_id == claimed.claim_id
    with migration_engine.begin() as db:
        verify_target(db, ledger)
        changed = db.execute(
            text(
                "UPDATE app.analytics_jobs SET lease_until=clock_timestamp()-interval '1 second' WHERE tenant_id=:tenant AND id=:job AND principal_id=:principal AND claim_id=:claim"
            ),
            {
                "tenant": ledger[3].tenant_id,
                "job": job.job_id,
                "principal": service.principal_id,
                "claim": claimed.claim_id,
            },
        )
        assert changed.rowcount == 1
    with pytest.raises(FinancialAccessDenied):
        async with authority.analytics_job_transaction(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
        ):
            pytest.fail("Expired claim reopened a service context")
    replacement = await authority.claim(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id
    )
    assert replacement.status == "claimed" and replacement.claim_id != claimed.claim_id
    assert replacement.evaluated_at == job.evaluated_at
    with pytest.raises(FinancialAccessDenied):
        async with authority.analytics_job_transaction(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
        ):
            pytest.fail("Reclaim revived the previous capability")
    async with authority.analytics_job_transaction(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id, replacement.claim_id
    ) as context:
        context.require_analytics_scope(context.scope)


async def test_enrollment_revocation_and_reenrollment_never_resurrect_old_jobs(
    ledger, analytics_service
):
    service = analytics_service
    enrollment = await enroll(ledger, service)
    job, claimed = await attempt(service, enrollment)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        revoked = await authority.revoke(context, enrollment.grant_id, uuid4())
    assert revoked.status == "revoked"
    with pytest.raises(FinancialAccessDenied):
        await authority.schedule(
            service.factory,
            service.principal_id,
            enrollment.grant_id,
            uuid4(),
            enrollment.policy_key,
        )
    with pytest.raises(FinancialAccessDenied):
        await authority.claim(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id
        )
    with pytest.raises(FinancialAccessDenied):
        async with authority.analytics_job_transaction(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
        ):
            pytest.fail("Revoked enrollment reached an analytics read")
    replacement = await enroll(ledger, service)
    assert replacement.grant_id != enrollment.grant_id
    new_job, _ = await attempt(service, replacement)
    assert new_job.job_id != job.job_id
    with pytest.raises(FinancialAccessDenied):
        await authority.claim(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id
        )


def verify_attempt_lookup_plan(db, ledger, job):
    """P2-23: probe retry-key access, without executing or timing a rebuild."""
    verify_target(db, ledger)
    # EXPLAIN on the PL/pgSQL wrapper hides its internal access path. Pin the
    # inspected statement to the installed scheduler, never execute catalog SQL.
    definition = db.scalar(
        text(
            "SELECT pg_get_functiondef("
            "'worker.analytics_job_schedule(uuid,uuid,uuid,text,date)'::regprocedure)"
        )
    )
    lookup = "FROM app.analytics_jobs WHERE grant_id=p_grant AND attempt_id=p_attempt FOR UPDATE"
    assert "SELECT * INTO j " + lookup in " ".join(definition.split())
    # Both grant-leading indexes can have identical cost on a tiny fixture.
    # Verify the exact unique access path independently of that tie-break.
    assert db.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM pg_index i "
            "JOIN pg_class c ON c.oid=i.indexrelid JOIN pg_am a ON a.oid=c.relam "
            "WHERE i.indrelid='app.analytics_jobs'::regclass AND a.amname='btree' "
            "AND i.indisvalid AND i.indisready AND i.indisunique AND i.indimmediate "
            "AND i.indpred IS NULL AND i.indnkeyatts=2 "
            "AND pg_get_indexdef(i.indexrelid,1,true)='grant_id' "
            "AND pg_get_indexdef(i.indexrelid,2,true)='attempt_id')"
        )
    )
    # Transaction-local capability probe, not a latency benchmark.
    db.execute(text("SET LOCAL enable_seqscan=off"))
    query = lookup.replace("p_grant", ":grant").replace("p_attempt", ":attempt")
    plan = db.scalar(
        text("EXPLAIN (FORMAT JSON, COSTS OFF) SELECT * " + query),
        {"grant": job.grant_id, "attempt": job.attempt_id},
    )[0]["Plan"]
    # Do not serialize plans or their bound identifiers in evidence.
    nodes = [plan]
    grant_indexed = attempt_checked = False
    while nodes:
        node = nodes.pop()
        nodes.extend(node.get("Plans", ()))
        condition = node.get("Index Cond", "")
        if node["Node Type"] in {"Index Scan", "Bitmap Index Scan"}:
            grant_indexed |= "grant_id =" in condition
        attempt_checked |= "attempt_id =" in condition or "attempt_id =" in node.get("Filter", "")
    assert grant_indexed and attempt_checked, "Retry plan must scope and check the full key"


async def test_completed_metadata_is_idempotent_without_reopening_financial_reads(
    ledger, analytics_service, migration_engine
):
    service = analytics_service
    enrollment = await enroll(ledger, service)
    job, claimed = await attempt(service, enrollment)
    async with authority.analytics_job_transaction(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
    ) as context:
        receipt = await authority.complete(context, "d" * 64)
    assert receipt.status == "completed" and receipt.generation == job.expected_generation
    assert receipt.job_id == job.job_id and receipt.principal_id == service.principal_id
    with migration_engine.begin() as db:
        verify_attempt_lookup_plan(db, ledger, job)
    replay = await authority.schedule(
        service.factory,
        service.principal_id,
        enrollment.grant_id,
        job.attempt_id,
        enrollment.policy_key,
    )
    assert replay.job_id == job.job_id and replay.status == "completed"
    assert replay.expected_generation == job.expected_generation
    another_attempt = await authority.schedule(
        service.factory, service.principal_id, enrollment.grant_id, uuid4(), enrollment.policy_key
    )
    assert another_attempt.job_id == job.job_id and another_attempt.status == "completed"
    duplicate = await authority.claim(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id
    )
    assert duplicate.status == "duplicate"
    assert duplicate.evaluated_at == job.evaluated_at
    with pytest.raises(FinancialAccessDenied):
        async with authority.analytics_job_transaction(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
        ):
            pytest.fail("Completed metadata reopened financial processing")


async def test_source_changes_supersede_only_the_attempt_and_allow_current_recomputation(
    insight_ledger, analytics_service, migration_engine
):
    ledger, service = insight_ledger, analytics_service
    enrollment = await enroll(ledger, service, policy=AnalyticsJobPolicy())
    job, claimed = await attempt(service, enrollment)
    await imported(ledger, "job-current-generation", -1700)
    with pytest.raises(FinancialConflict):
        async with authority.analytics_job_transaction(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
        ):
            pytest.fail("A stale running generation entered a financial read")
    stale = await authority.claim(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id
    )
    assert stale.status == "superseded"
    current, current_claim = await attempt(service, enrollment)
    assert current.job_id != job.job_id and current.expected_generation != job.expected_generation
    async with authority.analytics_job_transaction(
        service.factory,
        service.principal_id,
        enrollment.grant_id,
        current.job_id,
        current_claim.claim_id,
    ) as context:
        before = await readers.reader_execute(
            context,
            "balance_observations",
            text("SELECT 1"),
            {"account": ledger[8].id, "mode": "latest"},
        )
        assert before.all() == []
        # This actual legacy balance writer does not acquire the job's common
        # reconciliation mutex. Its later commit must not enter our read snapshot.
        async with tenant_transaction(ledger[0], ledger[1]) as owner:
            scope = await resolve_scope(owner, "workspace", [ledger[3].id])
            await finance.record_balance(
                owner,
                scope,
                ledger[8].id,
                "job-post-open-outside-history",
                BalanceInput(
                    Money(12345, "USD", 2),
                    None,
                    observed_at=datetime(2026, 10, 15, 12, tzinfo=timezone.utc),
                ),
            )
        after = await readers.reader_execute(
            context,
            "balance_observations",
            text("SELECT 1"),
            {"account": ledger[8].id, "mode": "latest"},
        )
        assert after.all() == []
        with pytest.raises(FinancialConflict):
            await authority.complete(context, "d" * 64)
    fresh, fresh_claim = await attempt(service, enrollment)
    assert fresh.expected_generation != current.expected_generation
    calls = (
        (
            "SELECT to_jsonb(value) FROM worker.analytics_job_quality_accounts(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:currency) value",
            {"workspaces": [ledger[3].id], "accounts": [ledger[8].id], "currency": "USD"},
        ),
        (
            "SELECT app.insight_scope(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:start,:end)",
            {
                "workspaces": [ledger[3].id],
                "accounts": [ledger[8].id],
                "start": enrollment.query.start,
                "end": enrollment.query.end_exclusive,
            },
        ),
    )
    for statement, values in calls:
        projected = None
        async with authority.analytics_job_transaction(
            service.factory,
            service.principal_id,
            enrollment.grant_id,
            fresh.job_id,
            fresh_claim.claim_id,
        ) as context:
            context.require_analytics_scope(context.scope)
            with pytest.raises(FinancialAccessDenied):
                projected = await readers.reader_scalar(context, statement, values)
        assert projected is None
    # The same fresh-snapshot guard must protect the canonical refresh, with no
    # partial derived/history publication after the out-of-history observation.
    with pytest.raises(FinancialAccessDenied):
        async with authority.analytics_job_transaction(
            service.factory,
            service.principal_id,
            enrollment.grant_id,
            fresh.job_id,
            fresh_claim.claim_id,
        ) as context:
            await run_job(context, AnalyticsJobPolicy())
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(db, ledger)
        for table in ("recurring_series", "recurring_history", "insights", "insight_history"):
            assert (
                db.scalar(
                    text(f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )
                == 0
            )


@pytest.mark.parametrize("root", ["consent", "principal", "namespace", "restore"])
async def test_current_authority_revocation_denies_queued_service_reads_and_publication(
    ledger, analytics_service, migration_engine, root
):
    service = analytics_service
    enrollment = await enroll(ledger, service)
    job, claimed = await attempt(service, enrollment)
    if root == "consent":
        await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    else:
        with migration_engine.begin() as db:
            verify_target(db, ledger)
            if root == "principal":
                changed = db.execute(
                    text(
                        "UPDATE worker.analytics_principals SET status='revoked' WHERE id=:id AND status='active'"
                    ),
                    {"id": service.principal_id},
                )
                assert changed.rowcount == 1
            elif root == "namespace":
                changed = db.execute(
                    text(
                        "UPDATE app.provider_namespaces SET status='revoked' WHERE tenant_id=:tenant AND id=:id AND status='active'"
                    ),
                    {"tenant": ledger[3].tenant_id, "id": ledger[0].kw["info"]["namespace_id"]},
                )
                assert changed.rowcount == 1
            else:
                head = db.execute(
                    text("SELECT seq,mac FROM app.privacy_authority WHERE singleton")
                ).one()
                db.execute(text("SELECT app.analytics_restore_quarantine()"))
                assert (
                    db.execute(
                        text("SELECT seq,mac FROM app.privacy_authority WHERE singleton")
                    ).one()
                    == head
                )
    with pytest.raises(FinancialAccessDenied):
        await authority.schedule(
            service.factory,
            service.principal_id,
            enrollment.grant_id,
            uuid4(),
            enrollment.policy_key,
        )
    with pytest.raises(FinancialAccessDenied):
        await authority.claim(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id
        )
    with pytest.raises(FinancialAccessDenied):
        async with authority.analytics_job_transaction(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
        ):
            pytest.fail("Revoked current authority entered financial service processing")
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(db, ledger)
        assert (
            db.scalar(
                text(
                    "SELECT (SELECT count(*) FROM app.recurring_history WHERE tenant_id=:tenant AND executor_job_id=:job)+(SELECT count(*) FROM app.insight_history WHERE tenant_id=:tenant AND executor_job_id=:job)"
                ),
                {"tenant": ledger[3].tenant_id, "job": job.job_id},
            )
            == 0
        )


@pytest.mark.parametrize("trusted_history_source", [JOB_SOURCE], indirect=True)
async def test_actual_background_job_persists_ready_canonical_insights_with_service_provenance(
    insight_ledger, trusted_history_source, analytics_service, migration_engine
):
    ledger, service = insight_ledger, analytics_service
    selected, rows = await acquire_source(ledger, trusted_history_source)
    policy = job_policy()
    enrollment = await enroll(ledger, service, chosen=selected.query, policy=policy)
    job, claimed = await attempt(service, enrollment, reporting_date=policy.reporting_date)
    accounts, ids = (trusted_history_source[2]["cash"].id,), tuple(row.id for row in rows)
    before = await bank_digest(ledger, migration_engine, accounts, ids)
    async with authority.analytics_job_transaction(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
    ) as context:
        receipt = await run_job(context, policy)
    assert receipt.status == "completed" and receipt.generation == job.expected_generation
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(db, ledger)
        provenance = db.execute(
            text(
                "SELECT 'recurring' AS kind,executor_principal_id,executor_claim_id,actor_id FROM app.recurring_history WHERE tenant_id=:tenant AND executor_job_id=:job UNION ALL SELECT 'insight' AS kind,executor_principal_id,executor_claim_id,actor_id FROM app.insight_history WHERE tenant_id=:tenant AND executor_job_id=:job"
            ),
            {"tenant": ledger[3].tenant_id, "job": job.job_id},
        ).all()
        assert provenance and {row.kind for row in provenance} == {"recurring", "insight"}
        assert all(
            row.executor_principal_id == service.principal_id
            and row.executor_claim_id == claimed.claim_id
            and row.actor_id is None
            for row in provenance
        )
        assert (
            db.scalar(
                text(
                    "SELECT authorizer_id FROM app.analytics_job_grants WHERE tenant_id=:tenant AND id=:grant"
                ),
                {"tenant": ledger[3].tenant_id, "grant": enrollment.grant_id},
            )
            == ledger[1].id
        )
        for table in ("recurring_history", "insight_history"):
            assert (
                db.scalar(
                    text(
                        f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant AND actor_id IS NOT NULL"
                    ),
                    {"tenant": ledger[3].tenant_id},
                )
                == 0
            )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.recurring_series WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            >= 1
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.insights WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            >= 1
        )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        # Read the service's committed result before any human producer runs.
        persisted = await insight_rules.list_insights(
            context, selected, evaluated_at=job.evaluated_at, profile=SOURCE_PROFILE
        )
        price = await committed_insight(
            context, selected, of_rule(persisted, "recurring_price_increase")
        )
    assert price.content["facts"]["old_amount_minor"] == "6000"
    assert price.content["facts"]["new_amount_minor"] == "7500"
    assert price.content["facts"]["change_minor"] == "1500"
    assert set(price.content["evidence_refs"]) == {str(identity) for identity in ids}
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        fresh = await insight_rules.refresh(
            context,
            selected,
            job.evaluated_at,
            profile=SOURCE_PROFILE,
            reporting_date=policy.reporting_date,
            policy=POLICY,
        )
    canonical = of_rule(fresh, "recurring_price_increase")
    assert canonical.id == price.id and canonical.content == price.content
    assert canonical.evidence_revision == price.evidence_revision
    assert await bank_digest(ledger, migration_engine, accounts, ids) == before


async def test_planless_job_preserves_preexisting_sibling_period_and_plan_insight_history(
    insight_ledger, planning_ledger, analytics_service, migration_engine
):
    ledger, service = insight_ledger, analytics_service
    assert planning_ledger is ledger
    old_choice = await selection(
        ledger, accounts=(ledger[8],), start=date(2026, 10, 1), end_exclusive=date(2026, 11, 1)
    )
    _, old_plan, _ = await make_plan(
        ledger, choice=old_choice, data=plan_data(ledger, start=date(2026, 10, 1))
    )
    old_bill, _ = await put_occurrence(
        ledger, old_choice, old_plan, data=occurrence_data(ledger, due=date(2026, 10, 4))
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        old = await insight_rules.refresh(
            context,
            old_choice,
            datetime(2026, 10, 1, 12, tzinfo=timezone.utc),
            reporting_date=date(2026, 10, 1),
            plan_id=old_plan.id,
        )
    old_insight = of_rule(old, "upcoming_confirmed_commitment")
    assert old_insight.content["evidence_refs"] == [str(old_bill.id)]
    chosen, current_plan, _ = await make_plan(ledger)
    bill, _ = await put_occurrence(
        ledger, chosen, current_plan, data=occurrence_data(ledger, due=date(2026, 11, 4))
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        current = await insight_rules.refresh(
            context,
            chosen,
            datetime(2026, 11, 1, 12, tzinfo=timezone.utc),
            reporting_date=date(2026, 11, 1),
            plan_id=current_plan.id,
        )
    current_insight = of_rule(current, "upcoming_confirmed_commitment")
    assert current_insight.effective_state == "active"
    assert current_insight.content["evidence_refs"] == [str(bill.id)]
    identities = [old_insight.id, current_insight.id]

    def protected():
        with migration_engine.begin() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            verify_target(db, ledger)
            params = {"tenant": ledger[3].tenant_id, "ids": identities}
            values = tuple(
                db.execute(
                    text(
                        "SELECT to_jsonb(i) FROM app.insights i WHERE tenant_id=:tenant AND id=ANY(CAST(:ids AS uuid[])) ORDER BY id"
                    ),
                    params,
                ).scalars()
            )
            history = tuple(
                db.execute(
                    text(
                        "SELECT to_jsonb(h) FROM app.insight_history h WHERE tenant_id=:tenant AND insight_id=ANY(CAST(:ids AS uuid[])) ORDER BY insight_id,revision"
                    ),
                    params,
                ).scalars()
            )
            assert len(values) == 2 and len(history) >= 2
            return values, history

    before = protected()
    policy = AnalyticsJobPolicy(reporting_date=date(2026, 11, 1))
    enrollment = await enroll(ledger, service, chosen=chosen.query, policy=policy)
    job, claimed = await attempt(service, enrollment, reporting_date=policy.reporting_date)
    # Canonical insight scope includes relevant planning metadata. A planless
    # enrollment cannot silently acquire that scope or publish a divergent proof.
    with pytest.raises(FinancialAccessDenied):
        async with authority.analytics_job_transaction(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
        ) as context:
            await run_job(context, policy)
    assert protected() == before


@pytest.mark.parametrize("evaluated", ["other_plan", "none"])
async def test_new_plan_specific_insight_cannot_be_inserted_for_an_allowed_support_plan(
    insight_ledger, planning_ledger, analytics_service, migration_engine, evaluated
):
    ledger, service = insight_ledger, analytics_service
    assert ledger is planning_ledger
    chosen, plan_a, _ = await make_plan(ledger)
    _, plan_b, _ = await make_plan(ledger, choice=chosen)
    occurrence_a = None
    if evaluated == "other_plan":
        occurrence_a, _ = await put_occurrence(
            ledger, chosen, plan_a, data=occurrence_data(ledger, due=date(2026, 11, 3), minor=2700)
        )
        assert occurrence_a.plan_id == plan_a.id and occurrence_a.state == "confirmed"
    occurrence, _ = await put_occurrence(
        ledger, chosen, plan_b, data=occurrence_data(ledger, due=date(2026, 11, 4))
    )
    # Produce real validated Owner content, then roll back only derivations so
    # this is a NEW INSERT key rather than an existing-row authorization check.
    async with tenant_transaction(ledger[0], ledger[1]) as owner:
        savepoint = await owner.session.begin_nested()
        try:
            proposed = await insight_rules.refresh(
                owner,
                chosen,
                datetime(2026, 11, 1, 12, tzinfo=timezone.utc),
                reporting_date=date(2026, 11, 1),
                plan_id=plan_b.id,
            )
            legitimate = of_rule(proposed, "upcoming_confirmed_commitment")
            assert legitimate.content["evidence_refs"] == [str(occurrence.id)]
            content, scope, evidence = (
                legitimate.content,
                legitimate.scope_key,
                legitimate.evidence_revision,
            )
        finally:
            await savepoint.rollback()
    async with tenant_transaction(ledger[0], ledger[1]) as owner:
        selected_scope = await resolve_scope(owner, "workspace", [ledger[3].id])
        bank_ids = tuple(
            row.id
            for row in await finance.list_transactions(owner, selected_scope, limit=100)
            if row.account_id in chosen.account_ids
        )
    bank = await bank_digest(ledger, migration_engine, chosen.account_ids, bank_ids)
    policy = AnalyticsJobPolicy(
        plan_id=plan_a.id if evaluated == "other_plan" else None, reporting_date=date(2026, 11, 1)
    )
    explicit = policy.enrollment_bounds(chosen.query, supporting_plan_ids=(plan_a.id, plan_b.id))
    async with tenant_transaction(ledger[0], ledger[1]) as owner:
        enrollment = await authority.authorize(
            owner,
            principal_id=service.principal_id,
            query=chosen.query,
            history_start=chosen.query.start,
            history_end=chosen.query.end_exclusive,
            policy_key=policy.key,
            request_id=uuid4(),
            policy_bounds=explicit,
        )

    def counts():
        with migration_engine.begin() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            verify_target(db, ledger)
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.insights WHERE tenant_id=:tenant AND key=:key"),
                    {"tenant": ledger[3].tenant_id, "key": content["key"]},
                )
                == 0
            )
            return tuple(
                db.scalar(
                    text(f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )
                for table in (
                    "insights",
                    "insight_history",
                    "recurring_series",
                    "recurring_history",
                )
            )

    before = counts()
    if evaluated == "other_plan":
        nullable = chosen.query.model_copy(update={"currency": None})
        async with tenant_transaction(ledger[0], ledger[1]) as owner:
            nullable_enrollment = await authority.authorize(
                owner,
                principal_id=service.principal_id,
                query=nullable,
                history_start=nullable.start,
                history_end=nullable.end_exclusive,
                policy_key=policy.key,
                request_id=uuid4(),
                policy_bounds=policy.enrollment_bounds(
                    nullable, supporting_plan_ids=(plan_a.id, plan_b.id)
                ),
            )
        nullable_job, nullable_claim = await attempt(
            service, nullable_enrollment, reporting_date=policy.reporting_date
        )
        async with authority.analytics_job_transaction(
            service.factory,
            service.principal_id,
            nullable_enrollment.grant_id,
            nullable_job.job_id,
            nullable_claim.claim_id,
        ) as context:
            narrowed = await select_owner(
                context, nullable.model_copy(update={"view": "personal", "currency": "USD"})
            )
            assert narrowed.account_ids == chosen.account_ids
            assert narrowed.query.currency == "USD" and narrowed.query.view == "personal"
            with pytest.raises(DBAPIError) as wrong_currency:
                async with context.session.begin_nested():
                    await context.session.scalar(
                        text("SELECT worker.analytics_job_validate_query(CAST(:query AS jsonb))"),
                        {
                            "query": narrowed.query.model_copy(
                                update={"currency": "EUR"}
                            ).model_dump_json()
                        },
                    )
            assert getattr(wrong_currency.value.orig, "sqlstate", None) == "42501"
        assert counts() == before
    # The read-only nullable-currency phase cannot consume the original claim's
    # lease or change its fixed-USD financial identity and producer proof.
    job, claimed = await attempt(service, enrollment, reporting_date=policy.reporting_date)
    async with authority.analytics_job_transaction(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
    ) as context:
        context.require_analytics_scope(context.scope)
        with pytest.raises(DBAPIError) as denied:
            async with context.session.begin_nested():
                await context.session.scalar(
                    text(
                        "SELECT app.insight_put(CAST(:ids AS uuid[]),CAST(:accounts AS uuid[]),:start,:end,:scope,CAST(:content AS jsonb),:evidence)"
                    ),
                    {
                        "ids": list(chosen.query.workspace_ids),
                        "accounts": list(chosen.account_ids),
                        "start": chosen.query.start,
                        "end": chosen.query.end_exclusive,
                        "scope": scope,
                        "content": json.dumps(content),
                        "evidence": evidence,
                    },
                )
        assert getattr(denied.value.orig, "sqlstate", None) == "42501"
        assert (
            getattr(denied.value.orig.diag, "message_primary", None)
            == "Automatic evaluated plan denied"
        )
    assert counts() == before
    if evaluated == "other_plan":
        # All input changes precede enrollment and claim. Reopen the same live
        # attempt after its denied savepoint; it may evaluate only plan A even
        # though B is explicitly readable as supporting proof metadata.
        async with authority.analytics_job_transaction(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
        ) as context:
            for changes in ({"view": "business"}, {"currency": "EUR"}):
                invalid_query = chosen.query.model_copy(update=changes)
                with pytest.raises(DBAPIError) as invalid_scope:
                    async with context.session.begin_nested():
                        await context.session.scalar(
                            text(
                                "SELECT worker.analytics_job_validate_query(CAST(:query AS jsonb))"
                            ),
                            {"query": invalid_query.model_dump_json()},
                        )
                assert getattr(invalid_scope.value.orig, "sqlstate", None) == "42501"
            assert counts() == before
            receipt = await run_job(context, policy)
        assert receipt.status == "completed" and receipt.generation == job.expected_generation
        async with tenant_transaction(ledger[0], ledger[1]) as owner:
            captured = await insight_rules.list_insights(
                owner, chosen, evaluated_at=job.evaluated_at
            )
            committed = await committed_insight(
                owner, chosen, of_rule(captured, "upcoming_confirmed_commitment")
            )
        assert occurrence_a is not None
        assert committed.content["evidence_refs"] == [str(occurrence_a.id)]
        assert committed.content["facts"]["occurrence_id"] == str(occurrence_a.id)
        assert committed.content["facts"]["minimum_minor"] == "2700"
        assert committed.content["facts"]["maximum_minor"] == "2700"
        assert committed.content["facts"]["currency"] == "USD"
        assert committed.content["facts"]["due_start"] == "2026-11-03"
        after = counts()  # Retains the explicit absence assertion for B's NEW key.
        assert after[0] > before[0] and after[1] > before[1]
        with migration_engine.begin() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            verify_target(db, ledger)
            provenance = db.execute(
                text(
                    "SELECT h.executor_job_id,h.executor_principal_id,h.executor_claim_id,h.actor_id,o.plan_id "
                    "FROM app.insight_history h JOIN app.insights i "
                    "ON(i.tenant_id,i.id)=(h.tenant_id,h.insight_id) "
                    "JOIN app.planning_occurrences o ON o.tenant_id=i.tenant_id "
                    "AND o.id=CAST(i.content->'facts'->>'occurrence_id' AS uuid) "
                    "WHERE h.tenant_id=:tenant AND h.insight_id=:insight ORDER BY h.revision"
                ),
                {"tenant": ledger[3].tenant_id, "insight": committed.id},
            ).all()
        assert provenance and all(
            tuple(row) == (job.job_id, service.principal_id, claimed.claim_id, None, plan_a.id)
            for row in provenance
        )
    assert await bank_digest(ledger, migration_engine, chosen.account_ids, bank_ids) == bank


async def test_service_reads_enforce_explicit_supporting_history_without_silent_expansion(
    ledger, analytics_service
):
    service = analytics_service
    support = await write(
        ledger, "job-supporting-history", -1100, transaction_date=date(2026, 10, 12)
    )
    await write(ledger, "job-reporting-period", -3300, transaction_date=date(2026, 11, 12))
    enrollment = await enroll(ledger, service, history_start=date(2026, 10, 1))
    job, claimed = await attempt(service, enrollment)
    async with authority.analytics_job_transaction(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
    ) as context:
        assert context.scope_bounds.history_start == date(2026, 10, 1)
        included = await readers.reader_execute(
            context,
            "transaction_detail",
            text("SELECT 1"),
            {"ids": [ledger[3].id], "id": support.id},
        )
        assert included.mappings().one()["id"] == support.id
        denied_calls = (
            ("transaction_detail", {"ids": [ledger[3].id], "id": uuid4()}),
            ("accounts", {"ids": [ledger[3].id], "accounts": [ledger[9].id], "currency": "USD"}),
            ("accounts", {"ids": [ledger[3].id], "accounts": [ledger[8].id], "currency": "EUR"}),
            ("workspace_kinds", {"ids": [ledger[4].id]}),
        )
        for operation, values in denied_calls:
            with pytest.raises(DBAPIError) as denied:
                async with context.session.begin_nested():
                    await readers.reader_execute(context, operation, text("SELECT 1"), values)
            assert getattr(denied.value.orig, "sqlstate", None) == "42501"
        headers = await readers.reader_execute(
            context,
            "owner_headers",
            text("SELECT 1"),
            {
                "workspaces": [ledger[3].id],
                "accounts": [ledger[8].id],
                "cursor": None,
                "limit": 25,
            },
        )
        assert len(headers.all()) == 2
    # Whole-account evidence must fail before reading if later retained facts
    # exceed the explicit support interval; filtering them out would fake coverage.
    await write(ledger, "job-outside-history", -2200, transaction_date=date(2026, 9, 12))
    current, current_claim = await attempt(service, enrollment)
    with pytest.raises(FinancialAccessDenied):
        async with authority.analytics_job_transaction(
            service.factory,
            service.principal_id,
            enrollment.grant_id,
            current.job_id,
            current_claim.claim_id,
        ):
            pytest.fail("Out-of-history source inventory reached the financial reader")


@pytest.mark.parametrize("trusted_history_source", [JOB_SOURCE], indirect=True)
async def test_actual_job_publication_serializes_before_revocation_and_never_replays_after_it(
    insight_ledger, trusted_history_source, analytics_service, migration_engine, monkeypatch
):
    ledger, service = insight_ledger, analytics_service
    selected, _ = await acquire_source(ledger, trusted_history_source)
    policy = job_policy()
    enrollment = await enroll(ledger, service, chosen=selected.query, policy=policy)
    job, claimed = await attempt(service, enrollment, reporting_date=policy.reporting_date)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row.id
            for row in await privacy.list_consents(context, limit=100)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )
    original_complete = authority.complete

    async def reader(captured, entered, release):
        async with authority.analytics_job_transaction(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
        ) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))

            async def paused(actual, revision):
                entered.set()
                await release.wait()
                return await original_complete(actual, revision)

            with monkeypatch.context() as patch:
                patch.setattr(authority, "complete", paused)
                captured["receipt"] = await run_job(context, policy)

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    captured = await run_fenced_read(reader, revoker, migration_engine, entered_timeout=12)
    assert captured["receipt"].status == "completed"
    with pytest.raises(FinancialAccessDenied):
        await authority.claim(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id
        )


@pytest.mark.parametrize("trusted_history_source", [JOB_SOURCE], indirect=True)
async def test_late_job_checkpoint_failure_rolls_back_real_derivations_and_retry_keeps_clock(
    insight_ledger, trusted_history_source, analytics_service, migration_engine, monkeypatch
):
    ledger, service = insight_ledger, analytics_service
    selected, _ = await acquire_source(ledger, trusted_history_source)
    policy = job_policy()
    enrollment = await enroll(ledger, service, chosen=selected.query, policy=policy)
    job, claimed = await attempt(service, enrollment, reporting_date=policy.reporting_date)

    def counts():
        with migration_engine.begin() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            verify_target(db, ledger)
            return tuple(
                db.scalar(
                    text(f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )
                for table in (
                    "recurring_series",
                    "insights",
                    "recurring_history",
                    "insight_history",
                )
            )

    assert counts() == (0, 0, 0, 0)
    reached = []

    async def fail(actual, revision):
        reached.append(actual.job_id)
        raise FinancialConflict("synthetic publication conflict")

    with monkeypatch.context() as patch:
        patch.setattr(authority, "complete", fail)
        with pytest.raises(FinancialConflict):
            async with authority.analytics_job_transaction(
                service.factory,
                service.principal_id,
                enrollment.grant_id,
                job.job_id,
                claimed.claim_id,
            ) as context:
                await run_job(context, policy)
    assert reached == [job.job_id] and counts() == (0, 0, 0, 0)
    retry = await authority.claim(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id
    )
    assert retry.status == "claimed" and retry.evaluated_at == job.evaluated_at
    async with authority.analytics_job_transaction(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id, retry.claim_id
    ) as context:
        assert (await run_job(context, policy)).status == "completed"
    assert all(value > 0 for value in counts())


@pytest.mark.parametrize("trusted_history_source", [JOB_SOURCE], indirect=True)
async def test_actual_service_sql_cannot_commit_derivations_without_the_same_job_checkpoint(
    insight_ledger, trusted_history_source, analytics_service, migration_engine
):
    ledger, service = insight_ledger, analytics_service
    selected, rows = await acquire_source(ledger, trusted_history_source)
    policy = job_policy()
    enrollment = await enroll(ledger, service, chosen=selected.query, policy=policy)
    job, claimed = await attempt(service, enrollment, reporting_date=policy.reporting_date)
    accounts, ids = (trusted_history_source[2]["cash"].id,), tuple(row.id for row in rows)
    bank = await bank_digest(ledger, migration_engine, accounts, ids)
    with pytest.raises(DBAPIError) as rejected:
        async with authority.analytics_job_transaction(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
        ) as context:
            actual = await select_owner(context, enrollment.query)
            generated = await insight_rules.refresh(
                context,
                actual,
                job.evaluated_at,
                profile=SOURCE_PROFILE,
                reporting_date=policy.reporting_date,
                policy=POLICY,
            )
            assert (
                of_rule(generated, "recurring_price_increase").content["facts"]["change_minor"]
                == "1500"
            )
            # Deliberately leave out the protected job completion. Real SQL
            # deferred constraints, not Python patches, must reject outer COMMIT.
    assert getattr(rejected.value.orig, "sqlstate", None) == "23514"
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(db, ledger)
        for table in (
            "recurring_series",
            "recurring_history",
            "insights",
            "insight_history",
        ):
            assert (
                db.scalar(
                    text(f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )
                == 0
            )
        assert (
            db.scalar(
                text("SELECT status FROM app.analytics_jobs WHERE tenant_id=:tenant AND id=:job"),
                {"tenant": ledger[3].tenant_id, "job": job.job_id},
            )
            == "running"
        )
    assert await bank_digest(ledger, migration_engine, accounts, ids) == bank


@pytest.mark.parametrize("mutation", ["corrected", "removed", "partial_history"])
@pytest.mark.parametrize("trusted_history_source", [JOB_SOURCE], indirect=True)
async def test_dirty_source_discovery_rebuilds_without_owner_request_and_old_delivery_cannot_publish(
    insight_ledger, trusted_history_source, analytics_service, migration_engine, mutation
):
    ledger, service = insight_ledger, analytics_service
    chosen, rows = await acquire_source(ledger, trusted_history_source)
    policy, config = job_policy(), worker_config(service)
    registry = {policy.key: policy}
    enrollment = await enroll(ledger, service, chosen=chosen.query, policy=policy)
    job, claimed = await attempt(service, enrollment, reporting_date=policy.reporting_date)
    # Capture this delayed claim before the first current-generation completion;
    # a new attempt UUID after completion must reuse that metadata checkpoint.
    delayed, delayed_claim = await attempt(
        service, enrollment, reporting_date=policy.reporting_date
    )
    assert (
        await execute_hint_async(config, hint(service, enrollment, job, claimed), registry)
        == "completed"
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        before = await insight_rules.list_insights(
            context, chosen, evaluated_at=job.evaluated_at, profile=SOURCE_PROFILE
        )
        price = await committed_insight(
            context, chosen, of_rule(before, "recurring_price_increase")
        )
    assert price.content["facts"]["old_amount_minor"] == "6000"
    assert price.content["facts"]["new_amount_minor"] == "7500"
    assert price.content["facts"]["change_minor"] == "1500"
    # The second claim still has not read or published financial data; replay
    # must not repair it after the source moves.
    idle = Captured()
    assert await reconcile_and_publish(config, registry, idle) == 0 and idle.hints == []
    if mutation == "partial_history":
        source, reader, _ = trusted_history_source
        acquisition = await start(ledger, source, kind="historical")
        assert await execute_page(source[1], acquisition, source[2], reader) == "more"
    else:
        latest = max(rows, key=lambda row: row.facts.transaction_date)
        changed = await write(
            ledger,
            "job-price-2",
            -9000 if mutation == "corrected" else -7500,
            target=trusted_history_source[2]["cash"],
            expected=latest.source_revision,
            transaction_date=latest.facts.transaction_date,
            merchant_name="Synthetic current job utility",
            status="removed" if mutation == "removed" else "posted",
        )
        assert changed.id == latest.id and changed.source_revision == latest.source_revision + 1
    accounts, ids = (trusted_history_source[2]["cash"].id,), tuple(row.id for row in rows)
    bank = await bank_digest(ledger, migration_engine, accounts, ids)
    captured = Captured()
    assert await reconcile_and_publish(config, registry, captured) == 1 and len(captured.hints) == 1
    current_hint = captured.hints[0]
    assert current_hint.job_id not in {job.job_id, delayed.job_id}
    try:
        result = await execute_hint_async(config, current_hint, registry)
    except Exception as error:
        raise AssertionError("Dirty automatic refresh: " + processing_failure(error)) from None
    assert result == "completed"
    assert (
        await execute_hint_async(
            config, hint(service, enrollment, delayed, delayed_claim), registry
        )
        == "superseded"
    )
    assert await execute_hint_async(config, current_hint, registry) == "duplicate"
    assert await reconcile_and_publish(config, registry, Captured()) == 0
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        actual = await insight_rules.get(context, chosen, price.id)
    assert actual.state == "resolved"
    assert await bank_digest(ledger, migration_engine, accounts, ids) == bank


@pytest.mark.parametrize("trusted_history_source", [JOB_SOURCE], indirect=True)
async def test_service_refresh_preserves_confirmed_category_series_override_and_dismissal_history(
    insight_ledger, trusted_history_source, analytics_service, migration_engine
):
    ledger, service = insight_ledger, analytics_service
    selected, rows = await acquire_source(ledger, trusted_history_source)
    policy = job_policy()
    enrollment = await enroll(ledger, service, chosen=selected.query, policy=policy)
    first, claimed = await attempt(service, enrollment, reporting_date=policy.reporting_date)
    async with authority.analytics_job_transaction(
        service.factory, service.principal_id, enrollment.grant_id, first.job_id, claimed.claim_id
    ) as context:
        assert (await run_job(context, policy)).status == "completed"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        insights = await insight_rules.list_insights(
            context, selected, evaluated_at=first.evaluated_at, profile=SOURCE_PROFILE
        )
        series = await recurring_series.list_series(context, selected)
    price = of_rule(insights, "recurring_price_increase")
    await dismiss(ledger, selected, price)
    assert series.items
    confirmed = await review_series(ledger, selected, series.items[0], amount_minor="1701")
    await category(ledger, rows[0], "expenses.equipment")
    accounts, ids = (trusted_history_source[2]["cash"].id,), tuple(row.id for row in rows)
    before = await bank_digest(ledger, migration_engine, accounts, ids)
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(db, ledger)
        protected = tuple(
            db.execute(
                text(
                    "SELECT revision,record,actor_id FROM app.recurring_history WHERE tenant_id=:tenant AND series_id=:series AND reason='reviewed' ORDER BY revision"
                ),
                {"tenant": ledger[3].tenant_id, "series": confirmed.id},
            ).all()
        )
        dismissed = tuple(
            db.execute(
                text(
                    "SELECT revision,record,actor_id FROM app.insight_history WHERE tenant_id=:tenant AND insight_id=:insight AND reason='dismissed' ORDER BY revision"
                ),
                {"tenant": ledger[3].tenant_id, "insight": price.id},
            ).all()
        )
        assert protected and dismissed
    second, claimed = await attempt(service, enrollment, reporting_date=policy.reporting_date)
    assert second.expected_generation != first.expected_generation
    async with authority.analytics_job_transaction(
        service.factory, service.principal_id, enrollment.grant_id, second.job_id, claimed.claim_id
    ) as context:
        with pytest.raises(TenantAccessDenied):
            context.require_scope(context.scope)
        try:
            produced = await run_job(context, policy)
        except Exception as error:
            raise AssertionError(
                "Protected automatic refresh: " + processing_failure(error)
            ) from None
        assert produced.status == "completed"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        current = await recurring_series.get(context, selected, confirmed.id)
        prior = await insight_rules.get(context, selected, price.id)
        record = await financial_history.record(
            context, await resolve_scope(context, "workspace", [ledger[3].id]), rows[0].id
        )
    assert current.state == "confirmed" and current.override == confirmed.override
    assert prior.state == "dismissed"
    assert record.category.confirmed and record.category.code == "expenses.equipment"
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(db, ledger)
        assert (
            tuple(
                db.execute(
                    text(
                        "SELECT revision,record,actor_id FROM app.recurring_history WHERE tenant_id=:tenant AND series_id=:series AND reason='reviewed' ORDER BY revision"
                    ),
                    {"tenant": ledger[3].tenant_id, "series": confirmed.id},
                ).all()
            )
            == protected
        )
        assert (
            tuple(
                db.execute(
                    text(
                        "SELECT revision,record,actor_id FROM app.insight_history WHERE tenant_id=:tenant AND insight_id=:insight AND reason='dismissed' ORDER BY revision"
                    ),
                    {"tenant": ledger[3].tenant_id, "insight": price.id},
                ).all()
            )
            == dismissed
        )
    assert await bank_digest(ledger, migration_engine, accounts, ids) == before


async def test_privacy_export_minimizes_own_enrollment_and_attempt_without_other_scope_or_claims(
    ledger, analytics_service, lifecycle_http, lifecycle_worker, lifecycle_control
):
    service = analytics_service
    enrollment = await enroll(ledger, service)
    job, claimed = await attempt(service, enrollment)
    async with authority.analytics_job_transaction(
        service.factory, service.principal_id, enrollment.grant_id, job.job_id, claimed.claim_id
    ) as context:
        assert (await authority.complete(context, "d" * 64)).status == "completed"
    other_account = await account(ledger, "job-export-unselected", workspace=ledger[4])
    other_query = query(ledger).model_copy(
        update={
            "view": "business",
            "workspace_ids": (ledger[4].id,),
            "account_ids": (other_account.id,),
        }
    )
    unrelated = await enroll(ledger, service, chosen=other_query)
    headers, export_job, _ = await request_job(lifecycle_http, ledger)
    exported_claim = await privacy_claim(ledger, export_job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, exported_claim) == "ready"
    client, *_ = lifecycle_http
    response = await client.get(
        f"/api/v1/privacy/jobs/{export_job['id']}/download", headers=headers
    )
    assert response.status_code == 200
    rows = [json.loads(line) for line in response.text.splitlines()]
    grants = [row for row in rows if row.get("record_type") == "analytics_job_enrollment"]
    attempts = [row for row in rows if row.get("record_type") == "analytics_job_attempt"]
    assert len(grants) == len(attempts) == 1
    assert set(grants[0]) == {
        "record_type",
        "grant_id",
        "workspace_id",
        "status",
        "created_at",
        "revoked_at",
    }
    assert grants[0]["grant_id"] == str(enrollment.grant_id) and grants[0]["workspace_id"] == str(
        ledger[3].id
    )
    assert grants[0]["status"] == "active" and grants[0]["revoked_at"] is None
    assert set(attempts[0]) == {
        "record_type",
        "job_id",
        "grant_id",
        "workspace_id",
        "status",
        "evaluated_at",
        "completed_at",
    }
    assert attempts[0]["job_id"] == str(job.job_id) and attempts[0]["grant_id"] == str(
        enrollment.grant_id
    )
    assert attempts[0]["workspace_id"] == str(ledger[3].id) and attempts[0]["status"] == "completed"
    assert (
        datetime.fromisoformat(attempts[0]["evaluated_at"].replace("Z", "+00:00"))
        == job.evaluated_at
    )
    assert attempts[0]["completed_at"] is not None
    for private in (
        service.principal_id,
        claimed.claim_id,
        unrelated.grant_id,
        enrollment.policy_key,
        enrollment.rights_revision,
        job.expected_generation,
    ):
        assert str(private) not in response.text


async def test_actual_privacy_erase_removes_service_jobs_grants_and_old_claim_authority(
    ledger, analytics_service, lifecycle_http, lifecycle_worker, lifecycle_control, migration_engine
):
    service = analytics_service
    enrollment = await enroll(ledger, service)
    job, claimed = await attempt(service, enrollment)
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(db, ledger)
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.analytics_jobs WHERE tenant_id=:tenant AND id=:job"),
                {"tenant": ledger[3].tenant_id, "job": job.job_id},
            )
            == 1
        )
    _, erasure, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
    privacy_hint = await privacy_claim(ledger, erasure["id"])
    assert await finish(lifecycle_worker, lifecycle_control, privacy_hint) == "waiting_backup"
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(db, ledger)
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.analytics_jobs WHERE tenant_id=:tenant AND id=:job"),
                {"tenant": ledger[3].tenant_id, "job": job.job_id},
            )
            == 0
        )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.analytics_job_grants WHERE tenant_id=:tenant AND id=:grant"
                ),
                {"tenant": ledger[3].tenant_id, "grant": enrollment.grant_id},
            )
            == 0
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM worker.analytics_job_contexts WHERE job_id=:job"),
                {"job": job.job_id},
            )
            == 0
        )
    with pytest.raises(FinancialAccessDenied):
        await authority.claim(
            service.factory, service.principal_id, enrollment.grant_id, job.job_id
        )


async def test_limit_one_discovery_advances_past_unknown_policy_to_registered_grant(
    ledger, analytics_service
):
    service = analytics_service
    first_policy = AnalyticsJobPolicy()
    second_policy = AnalyticsJobPolicy(reporting_date=date(2026, 11, 1))
    first = await enroll(ledger, service, policy=first_policy)
    second = await enroll(ledger, service, policy=second_policy)
    ordered = sorted(
        ((first, first_policy), (second, second_policy)), key=lambda pair: pair[0].grant_id
    )
    unknown, registered = ordered[0], ordered[1]
    captured, config = Captured(), worker_config(service)
    registry = {registered[1].key: registered[1]}
    assert unknown[1].key not in registry
    assert await reconcile_and_publish(config, registry, captured, limit=1) == 0
    assert captured.hints == []
    assert await reconcile_and_publish(config, registry, captured, limit=1) == 1
    assert len(captured.hints) == 1 and captured.hints[0].grant_id == registered[0].grant_id
    claimed = await authority.claim(
        service.factory, service.principal_id, registered[0].grant_id, captured.hints[0].job_id
    )
    assert claimed.status == "claimed" and claimed.claim_id == captured.hints[0].claim_id
    # Unknown policies remain fair skipped metadata, not terminal failures.
    rows = await authority.candidates(service.factory, service.principal_id, limit=1)
    assert len(rows) == 1 and rows[0]["grant_id"] == str(unknown[0].grant_id)


async def test_pending_limit_filters_revoked_lowest_job_before_returning_valid_work(
    ledger, analytics_service
):
    service = analytics_service
    grants = [await enroll(ledger, service), await enroll(ledger, service)]
    jobs = [
        await authority.schedule(
            service.factory, service.principal_id, grant.grant_id, uuid4(), grant.policy_key
        )
        for grant in grants
    ]
    invalid, valid = sorted(zip(grants, jobs), key=lambda pair: pair[1].job_id)
    async with tenant_transaction(ledger[0], ledger[1]) as owner:
        await authority.revoke(owner, invalid[0].grant_id, uuid4())
    pending = await authority.pending(service.factory, service.principal_id, limit=1)
    assert len(pending) == 1 and pending[0].job_id == valid[1].job_id
    assert pending[0].grant_id == valid[0].grant_id and pending[0].status == "pending"
    repeated = await authority.pending(service.factory, service.principal_id, limit=1)
    assert len(repeated) == 1 and repeated[0].job_id == valid[1].job_id
    await imported(ledger, "job-pending-stale-generation", -2300)
    fresh = await authority.schedule(
        service.factory, service.principal_id, valid[0].grant_id, uuid4(), valid[0].policy_key
    )
    assert fresh.expected_generation != valid[1].expected_generation
    current = await authority.pending(service.factory, service.principal_id, limit=1)
    assert len(current) == 1 and current[0].job_id == fresh.job_id


async def test_terminal_generation_requires_exact_claim_and_new_data_becomes_eligible(
    ledger, analytics_service, migration_engine
):
    service = analytics_service
    enrollment = await enroll(ledger, service)
    job, claimed = await attempt(service, enrollment)
    with pytest.raises(FinancialAccessDenied):
        await authority.fail(
            service.factory,
            service.principal_id,
            enrollment.grant_id,
            job.job_id,
            uuid4(),
            "scope_denied",
        )
    sibling, sibling_claim = await attempt(service, enrollment)
    assert sibling.job_id != job.job_id

    async def terminal(captured, entered, release):
        async with service.factory() as session, session.begin():
            captured["reader_pid"] = await session.scalar(text("SELECT pg_backend_pid()"))
            raw = await authority._scalar(
                session,
                "SELECT worker.analytics_job_fail(:principal,:grant,:job,:claim,:code)",
                {
                    "principal": service.principal_id,
                    "grant": enrollment.grant_id,
                    "job": job.job_id,
                    "claim": claimed.claim_id,
                    "code": "scope_denied",
                },
            )
            captured["closed"] = authority.JobFailure.model_validate(raw)
            entered.set()
            await release.wait()

    async def waiting_sibling(captured, attempting):
        async with service.factory() as session, session.begin():
            await session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
            # This statement captures the pre-terminal snapshot while the other
            # transaction still holds the reconciliation lock. Observe its real
            # wait before allowing the terminal transaction to commit.
            captured["waiting_pid"] = await session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            with pytest.raises(FinancialConflict):
                await authority._scalar(
                    session,
                    "SELECT worker.analytics_job_open(:principal,:grant,:job,:claim)",
                    {
                        "principal": service.principal_id,
                        "grant": enrollment.grant_id,
                        "job": sibling.job_id,
                        "claim": sibling_claim.claim_id,
                    },
                )
            await session.rollback()
            captured["sibling_denied"] = True

    captured = await run_fenced_read(terminal, waiting_sibling, migration_engine)
    closed = captured["closed"]
    assert captured["sibling_denied"] is True
    assert closed.status == "superseded" and closed.failure_code == "scope_denied"
    assert closed.generation == job.expected_generation
    assert await authority.candidates(service.factory, service.principal_id, limit=1) == ()
    assert await authority.pending(service.factory, service.principal_id, limit=1) == ()
    replay = await authority.schedule(
        service.factory, service.principal_id, enrollment.grant_id, uuid4(), enrollment.policy_key
    )
    assert replay.job_id == job.job_id and replay.status == "superseded"
    await imported(ledger, "job-new-generation-after-terminal", -3100)
    available = await authority.candidates(service.factory, service.principal_id, limit=1)
    assert len(available) == 1 and available[0]["grant_id"] == str(enrollment.grant_id)
    assert available[0]["expected_generation"] != job.expected_generation
    current, current_claim = await attempt(service, enrollment)
    assert current.job_id != job.job_id and current.expected_generation != job.expected_generation
    assert current_claim.status == "claimed"
    with pytest.raises(FinancialConflict):
        await authority.fail(
            service.factory,
            service.principal_id,
            enrollment.grant_id,
            job.job_id,
            claimed.claim_id,
            "retry_exhausted",
        )
