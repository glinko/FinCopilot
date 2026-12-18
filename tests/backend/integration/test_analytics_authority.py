"""Real sealed/current Owner-proof parity; no deadlines or privileges changed."""

import re

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import privacy
from fincopilot_api.migrations.versions import p221_0046_owner_authority as migration
from fincopilot_api.migrations.versions import p221_0049_analytics_collectors as current_collectors
from fincopilot_api.settings import load_migration_settings
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_contribution_batches import bank_digest
from test_finance import imported
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_privacy import clear_financial_consent

pytestmark = pytest.mark.integration
SIGNATURE = "app.analytics_owner_authority(uuid[])"
CALL = "SELECT app.analytics_owner_authority(CAST(:workspaces AS uuid[]))"


def guard(db, ledger):
    """Only this nonce-owned synthetic test database may replace the function."""
    settings = load_migration_settings()
    tenant = ledger[3].tenant_id
    assert tenant == ledger[0].kw["info"]["tenant_id"]
    assert tuple(
        db.execute(
            text("SELECT environment,data_mode,project,instance_id FROM infra.environment_guard")
        ).one()
    ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
    assert tuple(
        db.execute(
            text(
                "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls FROM pg_roles WHERE rolname=current_user"
            )
        ).one()
    ) == ("fincopilot_migrator", False, False, False, False, False)
    assert (
        db.scalar(text("SELECT slug FROM app.tenants WHERE id=:tenant"), {"tenant": tenant})
        == "finance-" + tenant.hex
    )
    assert (
        db.scalar(
            text(
                "SELECT owner_user_id FROM app.workspaces WHERE tenant_id=:tenant AND id=:workspace"
            ),
            {"tenant": tenant, "workspace": ledger[3].id},
        )
        == ledger[1].id
    )
    # 0047 changes only the separate private source primitive; Owner proof/OID/ACL
    # and this exact old/current comparison remain unchanged.
    assert db.scalar(text("SELECT version_num FROM app.alembic_version")) in {
        migration.revision,
        "p221_0047",
        "p221_0048",
        "p221_0049",
        "p222_0050",  # Staff agreement withdrawal does not alter Owner proof DDL.
        "p222_0051",  # Staff proof erasure does not alter Owner proof DDL.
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
    }


def install(engine, ledger, definition):
    assert definition in (
        migration.LEGACY_AUTHORITY_SQL,
        migration.AUTHORITY_SQL,
        current_collectors.RESTORE_ANALYTICS_AUTHORITY_SQL,
    )
    with engine.begin() as db:
        guard(db, ledger)
        db.execute(text(definition))


def fingerprint(engine, ledger):
    with engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        guard(db, ledger)
        return tuple(
            db.execute(
                text(
                    "SELECT p.oid,r.rolname,p.prosecdef,p.proconfig,p.proacl,has_function_privilege('fincopilot_app',p.oid,'EXECUTE'),has_function_privilege('fincopilot_worker',p.oid,'EXECUTE'),EXISTS(SELECT 1 FROM aclexplode(p.proacl) a WHERE a.grantee=0) FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner WHERE p.oid=CAST(:signature AS regprocedure)"
                ),
                {"signature": SIGNATURE},
            ).one()
        )


async def proof(ledger, workspace_ids, *, actor=None):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        assert await context.session.scalar(text("SHOW statement_timeout")) == "1500ms"
        assert await context.session.scalar(text("SHOW lock_timeout")) == "1s"
        result = await context.session.scalar(text(CALL), {"workspaces": list(workspace_ids)})
        assert isinstance(result, str) and re.fullmatch(r"[a-f0-9]{64}", result)
        return result


async def denied(ledger, workspace_ids, *, actor=None, expected="42501"):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        with pytest.raises(DBAPIError) as error:
            await context.session.scalar(text(CALL), {"workspaces": list(workspace_ids)})
    assert getattr(error.value.orig, "sqlstate", None) == expected


async def test_owner_authority_matches_sealed_legacy_proofs_and_preserves_function_privileges(
    ledger, migration_engine
):
    transaction = await imported(ledger)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[4].id, "financial_data", privacy.POLICY_VERSION)
    before = await bank_digest(
        ledger, migration_engine, (ledger[8].id, ledger[9].id), (transaction.id,)
    )
    properties = fingerprint(migration_engine, ledger)
    assert properties[1:3] == ("fincopilot_migrator", True)
    assert {value.replace(" ", "") for value in properties[3]} == {"search_path=pg_catalog,pg_temp"}
    assert properties[5:] == (True, False, False)
    selections = (
        (ledger[3].id,),
        (ledger[3].id, ledger[4].id),
        (ledger[4].id, ledger[3].id, ledger[4].id),
        (ledger[3].id,) * 100,
    )
    try:
        old, current, scoped = [], [], []
        for definition, results in (
            (migration.LEGACY_AUTHORITY_SQL, old),
            (migration.AUTHORITY_SQL, current),
            (current_collectors.RESTORE_ANALYTICS_AUTHORITY_SQL, scoped),
        ):
            install(migration_engine, ledger, definition)
            assert fingerprint(migration_engine, ledger) == properties
            results.extend([await proof(ledger, selection) for selection in selections])
        assert scoped == current == old
        assert current[0] == current[3] and current[1] == current[2]
        assert current[0] != current[1]
    finally:
        install(migration_engine, ledger, current_collectors.RESTORE_ANALYTICS_AUTHORITY_SQL)
    assert fingerprint(migration_engine, ledger) == properties
    assert (
        await bank_digest(ledger, migration_engine, (ledger[8].id, ledger[9].id), (transaction.id,))
        == before
    )


async def test_owner_authority_preserves_tenant_owner_consent_and_policy_denials(
    ledger, second_tenant, migration_engine
):
    selected = (ledger[3].id,)
    initial = await proof(ledger, selected)
    properties = fingerprint(migration_engine, ledger)
    try:
        for definition in (
            migration.LEGACY_AUTHORITY_SQL,
            migration.AUTHORITY_SQL,
            current_collectors.RESTORE_ANALYTICS_AUTHORITY_SQL,
        ):
            install(migration_engine, ledger, definition)
            assert await proof(ledger, selected) == initial
            await denied(ledger, selected, actor=ledger[2])
            await denied(ledger, (second_tenant[1].id,))
            await denied(second_tenant_as_ledger(ledger, second_tenant), selected)
            await denied(ledger, (ledger[5].id,))
            await denied(ledger, (), expected="23514")
            await denied(ledger, (None,), expected="23514")
            # The fixed database API, not only Python validation, rejects an
            # unsupported policy. No constraint or audit guard is disabled.
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                with pytest.raises(DBAPIError) as error:
                    await context.session.scalar(
                        text(
                            "SELECT app.privacy_grant(:workspace,'financial_data','unapproved-policy')"
                        ),
                        {"workspace": ledger[5].id},
                    )
            assert getattr(error.value.orig, "sqlstate", None) == "23514"
            await denied(ledger, (ledger[5].id,))
        await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
        for definition in (
            migration.LEGACY_AUTHORITY_SQL,
            migration.AUTHORITY_SQL,
            current_collectors.RESTORE_ANALYTICS_AUTHORITY_SQL,
        ):
            install(migration_engine, ledger, definition)
            await denied(ledger, selected)
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await privacy.grant(context, ledger[3].id, "financial_data", privacy.POLICY_VERSION)
        restored = []
        for definition in (
            migration.LEGACY_AUTHORITY_SQL,
            migration.AUTHORITY_SQL,
            current_collectors.RESTORE_ANALYTICS_AUTHORITY_SQL,
        ):
            install(migration_engine, ledger, definition)
            restored.append(await proof(ledger, selected))
        assert restored[0] == restored[1] == restored[2] and restored[0] != initial
    finally:
        install(migration_engine, ledger, current_collectors.RESTORE_ANALYTICS_AUTHORITY_SQL)
    assert fingerprint(migration_engine, ledger) == properties


def second_tenant_as_ledger(ledger, second):
    """Same real actor, explicitly different verified tenant session factory."""
    return (second[0], *ledger[1:])
