"""P2-02 actual database revocation fences and fixed-function least privilege."""

import asyncio
import hashlib
import json

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_scope as analytics
from fincopilot_api import attribution, privacy
from fincopilot_api.migrate import migration_head
from fincopilot_api.migrations.versions import (
    p202_0033_analytics as analytics_migration,
)
from fincopilot_api.migrations.versions import (
    p221_0046_owner_authority as current_authority,
)
from fincopilot_api.migrations.versions import (
    p221_0049_analytics_collectors as current_collectors,
)
from fincopilot_api.settings import load_migration_settings
from fincopilot_financial_domain.errors import FinancialAccessDenied
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_scope import granted_parts as granted_parts
from test_analytics_scope import query, recipient_query
from test_attribution import reviewed as reviewed
from test_finance import imported
from test_finance import ledger as ledger

pytestmark = pytest.mark.integration


async def wait_for_database_fence(engine, waiting_pid, reader_pid):
    """Observe real blocking, not just an unscheduled coroutine or elapsed sleep."""

    def blocks():
        with engine.connect() as db:
            blockers = db.scalar(text("SELECT pg_blocking_pids(:pid)"), {"pid": waiting_pid})
            return reader_pid in blockers

    while not await asyncio.to_thread(blocks):
        await asyncio.sleep(0.005)


async def run_fenced_read(reader, revoker, migration_engine, *, entered_timeout=5):
    entered, release, attempting = asyncio.Event(), asyncio.Event(), asyncio.Event()
    captured = {}

    async def reading():
        await reader(captured, entered, release)

    async def revoking():
        await revoker(captured, attempting)

    read_task = asyncio.create_task(reading())
    revoke_task = None
    try:
        await asyncio.wait_for(entered.wait(), entered_timeout)
        revoke_task = asyncio.create_task(revoking())
        await asyncio.wait_for(attempting.wait(), 5)
        # The actual application lock_timeout remains1000ms; observe/release
        # inside it instead of extending any SQL or task timeout.
        await asyncio.wait_for(
            wait_for_database_fence(
                migration_engine, captured["waiting_pid"], captured["reader_pid"]
            ),
            0.7,
        )
        assert not revoke_task.done(), "Revocation bypassed the active financial read fence"
    finally:
        release.set()
        pending = [read_task] + ([revoke_task] if revoke_task is not None else [])
        await asyncio.wait_for(asyncio.gather(*pending), 5)
    return captured


async def test_owner_read_serializes_consent_revocation_and_denies_saved_authority(
    ledger, migration_engine
):
    await imported(ledger, "analytics-race-owner", -12000)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row.id
            for row in await privacy.list_consents(context, limit=100)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )

    async def reader(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            captured["selected"] = await analytics.select_owner(
                context, query("personal", ledger[3])
            )
            captured["saved"] = await analytics.owner_records(context, captured["selected"])
            assert len(captured["saved"].items) == 1
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    captured = await run_fenced_read(reader, revoker, migration_engine)
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await analytics.resolve_owner_evidence(
                context, captured["selected"], captured["saved"].evidence[0]
            )
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await analytics.validate_owner_cache(context, captured["selected"], captured["saved"])


async def test_recipient_read_serializes_grant_revocation_and_denies_saved_authority(
    ledger, granted_parts, migration_engine
):
    first, second, *_ = granted_parts

    async def reader(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            captured["selected"] = await analytics.select_recipient(
                context, recipient_query(ledger, first, second)
            )
            captured["saved"] = await analytics.recipient_summary(context, captured["selected"])
            assert captured["saved"].data["totals"][0]["amount_minor"] == "15000"
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await attribution.revoke(context, first)

    captured = await run_fenced_read(reader, revoker, migration_engine)
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await analytics.resolve_recipient_evidence(
                context, captured["selected"], captured["saved"].evidence[0]
            )
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await analytics.validate_recipient_cache(
                context, captured["selected"], captured["saved"]
            )


@pytest.mark.parametrize(
    "signature",
    [
        pytest.param("app.analytics_owner_authority(uuid[])", id="owner-authority"),
        pytest.param("app.analytics_recipient_selected(uuid,uuid[])", id="recipient-selected"),
    ],
)
async def test_analytics_functions_keep_fixed_search_path_and_no_private_table_authority(
    ledger, migration_engine, signature
):
    with migration_engine.connect() as db:
        security, configuration, owner = db.execute(
            text(
                "SELECT p.prosecdef,p.proconfig,r.rolname FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner "
                "WHERE p.oid=CAST(:signature AS regprocedure)"
            ),
            {"signature": signature},
        ).one()
        public_execute = db.scalar(
            text(
                "SELECT EXISTS(SELECT 1 FROM pg_proc p,"
                "LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) a "
                "WHERE p.oid=CAST(:signature AS regprocedure) AND a.grantee=0 AND a.privilege_type='EXECUTE')"
            ),
            {"signature": signature},
        )
    assert security is True
    assert owner == "fincopilot_migrator"
    assert {value.replace(" ", "") for value in configuration} == {"search_path=pg_catalog,pg_temp"}
    assert public_execute is False
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        permitted, create_schema = (
            await context.session.execute(
                text(
                    "SELECT has_function_privilege(current_user,:signature,'EXECUTE'),"
                    "has_schema_privilege(current_user,'app','CREATE')"
                ),
                {"signature": signature},
            )
        ).one()
        assert tuple((permitted, create_schema)) == (True, False)
        with pytest.raises(DBAPIError) as denied:
            async with context.session.begin_nested():
                await context.session.execute(
                    text("UPDATE app.business_projections SET projection=projection WHERE false")
                )
        assert denied.value.orig.sqlstate == "42501"


async def test_analytics_function_only_downgrade_upgrade_preserves_nonempty_data_and_acl(
    ledger, migration_engine, monkeypatch
):
    """Only0033's two functions disappear; the owned database always returns to head."""
    settings = load_migration_settings()
    head = migration_head()
    assert head in {
        "p202_0033",
        "p204_0034",
        "p213_0035",
        "p205_0036",
        "p206_0037",
        "p210_0038",
        "p211_0039",
        "p214_0040",
        "p226_pref1",
        # 0041 changes only insight scope/catalogue; the full function/ACL and
        # nonempty data fingerprints below also cover its new private wrapper.
        "p214_0041",
        # 0042 staff functions/privacy wrappers own neither of0033's functions.
        # Existing all-function/ACL and nonempty-data fingerprints stay exact.
        "p215_0042",
        "p216_merge1",  # Empty merge owns no domain DDL; exact fingerprints remain.
        "p216_0043",  # Plan picker owns neither analytics function; preserve its ACL too.
        "p219_0044",  # Bounded contribution read helper; all prior DDL/ACL fingerprints stay exact.
        "p221_0045",  # Additive invalidation metadata owns neither analytics function.
        "p221_0046",  # Current compatible authority definition is restored after legacy DDL.
        "p221_0047",  # Private source primitive is untouched by the Owner DDL roundtrip.
        "p221_0048",  # Private job metadata retains the same human Owner guard.
        "p221_0049",  # Scoped reader body/ACL is restored after sealed DDL.
        "p222_0050",  # Staff agreement withdrawal owns neither analytics function.
        "p222_0051",  # Staff proof erasure owns neither analytics function.
        "p231_0052",
        "p238_0053",  # Management-only functions preserve the owned analytics DDL.
        "p225_0054",  # Origin wrappers own none of these analytics/transfer bodies.
        "p225_0055",  # Only the private demo reset leaf changes.
        "p240_0056",  # Additive public-brand DDL owns no financial function or ACL.
        "p241_0057",  # Additive enrollment DDL owns no financial function or ACL.
        "p241_0058",  # Private enrollment restore hook preserves financial bodies/ACLs.
        "p225_0059",  # Owner status cardinality helper preserves financial bodies/ACLs.
        "p248_0060",  # Platform lifecycle preserves financial functions and ACLs.
        "p235_0062",  # Isolated statistics preserve financial contracts.
        "p235_0063",
        "p236_0064",
        "p249_0065",
        "p250_0066",
        "p234_0067",
        "p232_0068",
        "p233_0069",  # Admin metadata leaves financial ACLs intact.
        "p229_0070",  # Quiltt pin metadata preserves financial ACLs.
    }, "Review scope before testing a later head"
    transaction = await imported(ledger, "analytics-roundtrip-preserved", -12000)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        selected = await analytics.select_owner(context, query("personal", ledger[3]))
        saved = await analytics.owner_records(context, selected)
    signatures = {
        "app.analytics_owner_authority(uuid[])",
        "app.analytics_recipient_selected(uuid,uuid[])",
    }

    def guarded(db):
        actual = db.execute(
            text("SELECT environment,data_mode,project,instance_id FROM infra.environment_guard")
        ).one()
        assert tuple(actual) == (
            "development",
            "synthetic",
            "fincopilot-dev",
            settings.instance_id,
        )
        role = db.execute(
            text(
                "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls "
                "FROM pg_roles WHERE rolname=current_user"
            )
        ).one()
        assert tuple(role) == ("fincopilot_migrator", False, False, False, False, False)
        db.execute(text("SELECT pg_advisory_xact_lock(7093001)"))

    def functions(db):
        rows = db.execute(
            text(
                "SELECT n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')',"
                "md5(pg_get_functiondef(p.oid)),p.prosecdef,p.proconfig,p.proacl::text,r.rolname "
                "FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace "
                "JOIN pg_roles r ON r.oid=p.proowner WHERE n.nspname='app' AND p.prokind IN ('f','p')"
            )
        ).all()
        return {
            name.replace(", ", ","): (
                definition,
                security,
                tuple(configuration or ()),
                acl,
                owner,
            )
            for name, definition, security, configuration, acl, owner in rows
        }

    def preserved_data(db):
        preparer = db.dialect.identifier_preparer
        tables = db.execute(
            text(
                "SELECT c.relname,r.rolname,c.relrowsecurity,c.relforcerowsecurity "
                "FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                "JOIN pg_roles r ON r.oid=c.relowner WHERE n.nspname='app' AND c.relkind IN ('r','p')"
            )
        ).all()
        counts = {
            name: (
                db.scalar(text("SELECT count(*) FROM app." + preparer.quote(name))),
                owner,
                rls,
                force,
            )
            for name, owner, rls, force in tables
        }
        columns = db.execute(
            text(
                "SELECT table_name,column_name,data_type,udt_schema,udt_name,is_nullable,column_default "
                "FROM information_schema.columns WHERE table_schema='app' ORDER BY table_name,ordinal_position"
            )
        ).all()
        column_digest = hashlib.sha256(
            json.dumps([tuple(row) for row in columns]).encode()
        ).hexdigest()
        bank_digest = db.scalar(
            text(
                "SELECT md5(jsonb_build_array(t.id,t.account_id,t.source_revision,v.amount_minor,"
                "v.source_amount_minor,v.source_sign,v.currency,v.transaction_date,v.status)::text) "
                "FROM app.transactions t JOIN app.transaction_versions v "
                "ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision "
                "WHERE t.tenant_id=:tenant AND t.id=:id"
            ),
            {"tenant": ledger[3].tenant_id, "id": transaction.id},
        )
        assert bank_digest is not None
        return counts, column_digest, bank_digest

    with migration_engine.begin() as db:
        guarded(db)
        assert db.scalar(text("SELECT version_num FROM app.alembic_version")) == head
        before_functions = functions(db)
        before_data = preserved_data(db)
    assert signatures <= set(before_functions)
    try:
        with migration_engine.begin() as db:
            guarded(db)
            # Exercise only the sealed0033 function DDL. Never downgrade later
            # relationship/coverage tables or rewrite their revision ledger.
            with monkeypatch.context() as patch:
                patch.setattr(
                    analytics_migration,
                    "op",
                    Operations(MigrationContext.configure(db)),
                )
                analytics_migration.downgrade()
        with migration_engine.begin() as db:
            guarded(db)
            assert db.scalar(text("SELECT version_num FROM app.alembic_version")) == head
            downgraded = functions(db)
            assert set(before_functions) - set(downgraded) == signatures
            assert downgraded == {
                key: value for key, value in before_functions.items() if key not in signatures
            }
            assert preserved_data(db) == before_data
    finally:
        # A committed function removal or an assertion failure must not strand
        # the disposable fixture without the exact definitions at its current head.
        with migration_engine.begin() as db:
            guarded(db)
            with monkeypatch.context() as patch:
                patch.setattr(
                    analytics_migration,
                    "op",
                    Operations(MigrationContext.configure(db)),
                )
                analytics_migration.upgrade()
            if head in {
                "p221_0046",
                "p221_0047",
                "p221_0048",
                "p221_0049",
                "p222_0050",
                "p222_0051",
                "p231_0052",
                "p238_0053",  # Management-only functions preserve the owned analytics DDL.
                "p225_0054",  # Origin wrappers own none of these analytics/transfer bodies.
                "p225_0055",  # Only the private demo reset leaf changes.
                "p240_0056",  # Additive public-brand DDL preserves owned functions.
                "p241_0057",  # Additive enrollment DDL preserves owned functions.
                "p241_0058",  # Private enrollment restore hook preserves financial bodies/ACLs.
                "p225_0059",  # Owner status cardinality helper preserves financial bodies/ACLs.
                "p248_0060",  # Platform lifecycle preserves financial functions and ACLs.
                "p235_0062",  # Isolated statistics preserve financial contracts.
                "p235_0063",
                "p236_0064",
                "p249_0065",
                "p250_0066",
                "p234_0067",
                "p232_0068",
                "p233_0069",  # Admin metadata leaves financial ACLs intact.
                "p229_0070",  # Quiltt pin metadata preserves financial ACLs.
            }:
                # Exercise the old DDL, then replay the actual compatible forward
                # definition. Keep every all-function/ACL/data fingerprint exact.
                with monkeypatch.context() as patch:
                    patch.setattr(
                        current_authority, "op", Operations(MigrationContext.configure(db))
                    )
                    current_authority.upgrade()
            if head in {
                "p221_0049",
                "p222_0050",
                "p222_0051",
                "p231_0052",
                "p238_0053",
                "p225_0054",
                "p225_0055",
                "p240_0056",
                "p241_0057",
                "p241_0058",  # Private enrollment restore hook preserves financial bodies/ACLs.
                "p225_0059",  # Owner status cardinality helper preserves financial bodies/ACLs.
                "p248_0060",  # Platform lifecycle preserves financial functions and ACLs.
                "p235_0062",  # Isolated statistics preserve financial contracts.
                "p235_0063",
                "p236_0064",
                "p249_0065",
                "p250_0066",
                "p234_0067",
                "p232_0068",
                "p233_0069",  # Admin metadata leaves financial ACLs intact.
                "p229_0070",  # Quiltt pin metadata preserves financial ACLs.
            }:
                db.execute(text(current_collectors.RESTORE_ANALYTICS_AUTHORITY_SQL))
                db.execute(text(current_collectors.RESTORE_ACL_SQL))
    with migration_engine.begin() as db:
        guarded(db)
        assert db.scalar(text("SELECT version_num FROM app.alembic_version")) == head
        assert functions(db) == before_functions
        assert preserved_data(db) == before_data
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        delivered = await analytics.validate_owner_cache(context, selected, saved)
        assert delivered.items == saved.items
