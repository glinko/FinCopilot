"""Provider substrate: real non-bypass PostgreSQL, synthetic records only."""

import asyncio
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import privacy
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import imported
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant

pytestmark = pytest.mark.integration

TABLES = (
    "provider_configurations",
    "provider_profiles",
    "provider_source_bindings",
    "account_external_refs",
    "transaction_external_refs",
    "provider_route_revisions",
    "sync_runs",
    "sync_checkpoints",
    "webhook_events",
    "event_outbox",
    "transaction_enrichments",
    "source_readiness",
)
PROOF = "a" * 64


@pytest.fixture
async def substrate(ledger, migration_engine):
    factory, actor, _, workspace, _, _, _, connection, account, _ = ledger
    transaction = await imported(ledger)
    params = {
        "tenant": workspace.tenant_id,
        "ws": workspace.id,
        "connection": connection.id,
        "account": account.id,
        "tx": transaction.id,
        "actor": actor.id,
        "cfg": uuid4(),
        "profile": uuid4(),
        "binding": uuid4(),
        "proof": PROOF,
    }
    with migration_engine.begin() as db:
        db.execute(
            text("""INSERT INTO app.provider_configurations
              (id,tenant_id,adapter,environment,configuration_ref,status)
              VALUES (:cfg,:tenant,'mock','synthetic','storage_fixture','active')"""),
            params,
        )
        db.execute(
            text("""INSERT INTO app.provider_profiles
              (id,tenant_id,configuration_id,authorized_user_id,external_id)
              VALUES (:profile,:tenant,:cfg,:actor,'synthetic-profile')"""),
            params,
        )
        db.execute(
            text("""INSERT INTO app.provider_source_bindings
              (id,tenant_id,workspace_id,connection_id,configuration_id,profile_id,external_connection_id,status,proof_digest)
              VALUES (:binding,:tenant,:ws,:connection,:cfg,:profile,'synthetic-connection','verified',:proof)"""),
            params,
        )
        db.execute(
            text("""INSERT INTO app.account_external_refs
              (tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest)
              VALUES (:tenant,:ws,:connection,:binding,:account,'synthetic-account',:proof)"""),
            params,
        )
    try:
        yield params
    finally:
        with migration_engine.begin() as db:
            for table in (
                "transaction_enrichments",
                "event_outbox",
                "webhook_events",
                "sync_checkpoints",
                "sync_runs",
                "source_readiness",
                "provider_route_revisions",
                "transaction_external_refs",
                "account_external_refs",
                "provider_source_bindings",
                "provider_profiles",
                "provider_configurations",
            ):
                db.execute(text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), params)


def route(db, params, revision=1, **changes):
    values = {
        **params,
        "revision": revision,
        "enricher": params["binding"],
        "enrichment_config": params["cfg"],
        "mode": "embedded",
        "approved": False,
        "upstream": None,
        **changes,
    }
    return db.execute(
        text("""INSERT INTO app.provider_route_revisions
        (tenant_id,workspace_id,binding_id,account_id,revision,accounts_binding_id,
         balances_binding_id,transactions_binding_id,enrichment_binding_id,enrichment_configuration_id,enrichment_mode,
         external_processing_approved,upstream_enrichment_enabled)
        VALUES (:tenant,:ws,:binding,:account,:revision,:binding,:binding,:binding,:enricher,:enrichment_config,
          :mode,:approved,:upstream) RETURNING id"""),
        values,
    ).scalar_one()


async def test_substrate_runtime_is_non_bypass_and_writers_are_closed(
    ledger, substrate, migration_engine
):
    factory, actor, *_ = ledger
    with migration_engine.connect() as db:
        for table in TABLES:
            assert db.execute(
                text("""SELECT relrowsecurity AND relforcerowsecurity FROM pg_class
                WHERE oid=to_regclass(:table)"""),
                {"table": "app." + table},
            ).scalar_one()
    async with tenant_transaction(factory, actor) as context:
        assert not (
            await context.session.execute(
                text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user")
            )
        ).scalar_one()
        for table in TABLES:
            with pytest.raises(DBAPIError):
                async with context.session.begin_nested():
                    await context.session.execute(text(f"DELETE FROM app.{table}"))
            assert not (
                await context.session.execute(
                    text("SELECT has_table_privilege(current_user,:table,'INSERT,UPDATE,DELETE')"),
                    {"table": "app." + table},
                )
            ).scalar_one()
        for table in TABLES[:2]:
            with pytest.raises(DBAPIError):
                async with context.session.begin_nested():
                    await context.session.execute(text(f"SELECT * FROM app.{table}"))
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.provider_source_bindings"))
        ).scalar_one() == 1


async def test_source_owner_consent_and_stale_generation(ledger, substrate, migration_engine):
    factory, actor, other, workspace, *_ = ledger
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.tenant_memberships SET role='tenant_admin' WHERE tenant_id=:tenant AND user_id=:other"
            ),
            {**substrate, "other": other.id},
        )
    async with tenant_transaction(factory, other) as context:
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.provider_source_bindings"))
        ).scalar_one() == 0
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.provider_lock_source(:binding,1,1,1)"), substrate
                )
    async with tenant_transaction(factory, actor) as context:
        await context.session.execute(
            text("SELECT app.provider_lock_source(:binding,1,1,1)"), substrate
        )
        for value in (0, 2, None):
            with pytest.raises(DBAPIError):
                async with context.session.begin_nested():
                    await context.session.execute(
                        text("SELECT app.provider_lock_source(:binding,:generation,1,1)"),
                        {**substrate, "generation": value},
                    )
        grant = next(
            c
            for c in await privacy.list_consents(context)
            if c.workspace_id == workspace.id and c.purpose == "financial_data"
        )
        await privacy.revoke(context, grant.id)
    async with tenant_transaction(factory, actor) as context:
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.account_external_refs"))
        ).scalar_one() == 0
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.provider_lock_source(:binding,1,1,1)"), substrate
                )


async def test_scoped_refs_routes_and_enrichment_preserve_bank_history(
    ledger, substrate, migration_engine
):
    with migration_engine.begin() as db:
        before = db.execute(
            text("SELECT to_jsonb(t) FROM app.transactions t WHERE id=:tx"), substrate
        ).scalar_one()
        route(db, substrate)
        db.execute(
            text("""INSERT INTO app.transaction_external_refs
            (tenant_id,workspace_id,binding_id,account_id,transaction_id,external_id,proof_digest)
            VALUES (:tenant,:ws,:binding,:account,:tx,'synthetic-tx',:proof)"""),
            substrate,
        )
        db.execute(
            text("""INSERT INTO app.transaction_external_refs
            (tenant_id,workspace_id,binding_id,account_id,transaction_id,external_id,proof_digest)
            VALUES (:tenant,:ws,:binding,:account,:tx,'synthetic-posted-alias',:proof)"""),
            substrate,
        )
        for result_revision in (1, 2):
            db.execute(
                text("""INSERT INTO app.transaction_enrichments
                (tenant_id,workspace_id,binding_id,account_id,configuration_id,transaction_id,source_revision,
                 route_revision,result_revision,status)
                VALUES (:tenant,:ws,:binding,:account,:cfg,:tx,1,1,:result,'complete')"""),
                {**substrate, "result": result_revision},
            )
        assert (
            db.execute(
                text("SELECT to_jsonb(t) FROM app.transactions t WHERE id=:tx"), substrate
            ).scalar_one()
            == before
        )
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.transaction_enrichments WHERE transaction_id=:tx AND confidence IS NULL"
                ),
                substrate,
            ).scalar_one()
            == 2
        )
        for sql, params in (
            (
                "UPDATE app.transaction_enrichments SET category='changed' WHERE transaction_id=:tx",
                substrate,
            ),
            (
                "UPDATE app.account_external_refs SET external_id='renamed' WHERE account_id=:account",
                substrate,
            ),
            (
                "UPDATE app.provider_route_revisions SET revision=2 WHERE account_id=:account",
                substrate,
            ),
            (
                "UPDATE app.provider_profiles SET external_id='renamed',generation=2 WHERE id=:profile",
                substrate,
            ),
        ):
            with pytest.raises(DBAPIError), db.begin_nested():
                db.execute(text(sql), params)
        with pytest.raises(DBAPIError), db.begin_nested():
            route(db, substrate)
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(
                text("""INSERT INTO app.transaction_enrichments
                (tenant_id,workspace_id,binding_id,account_id,configuration_id,transaction_id,source_revision,
                 route_revision,result_revision,status)
                VALUES (:tenant,:ws,:binding,:account,:cfg,:tx,99,1,3,'complete')"""),
                substrate,
            )


@pytest.mark.parametrize("upstream,approved", [(None, True), (True, True), (False, False)])
async def test_route_cannot_duplicate_or_assume_external_processing(
    substrate, migration_engine, upstream, approved
):
    with migration_engine.begin() as db:
        with pytest.raises(DBAPIError), db.begin_nested():
            route(db, substrate, mode="external", approved=approved, upstream=upstream)
        route(db, substrate, mode="external", approved=True, upstream=False)


async def test_cross_workspace_and_cross_tenant_links_denied(ledger, substrate, migration_engine):
    _, _, _, _, business, *_ = ledger
    with migration_engine.begin() as db:
        for changes in ({"ws": business.id}, {"tenant": uuid4()}, {"account": uuid4()}):
            with pytest.raises(DBAPIError), db.begin_nested():
                route(db, {**substrate, **changes})
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(
                text("""INSERT INTO app.account_external_refs
                  (tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest)
                  VALUES (:tenant,:ws,:connection,:binding,:account,'bad-scope',:proof)"""),
                {**substrate, "ws": business.id},
            )


async def test_checkpoint_inbox_outbox_replays_are_source_scoped(substrate, migration_engine):
    params = {**substrate, "run": uuid4(), "key": uuid4(), "event": uuid4()}
    with migration_engine.begin() as db:
        params["consent"] = db.execute(
            text(
                "SELECT id FROM app.consents WHERE tenant_id=:tenant AND workspace_id=:ws AND purpose='financial_data' AND revoked_at IS NULL"
            ),
            params,
        ).scalar_one()
        run_sql = text("""INSERT INTO app.sync_runs
          (id,tenant_id,workspace_id,binding_id,binding_generation,profile_generation,configuration_generation,consent_id,consent_revision,kind,idempotency_key)
          VALUES (:run,:tenant,:ws,:binding,1,1,1,:consent,1,'initial',:key)""")
        db.execute(run_sql, params)
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(run_sql, {**params, "run": uuid4()})
        checkpoint = text("""INSERT INTO app.sync_checkpoints
          (tenant_id,binding_id,stream,revision,run_id,binding_generation,profile_generation,configuration_generation,consent_id,consent_revision,sealed_cursor)
          VALUES (:tenant,:binding,'transactions',1,:run,:gen,1,1,:consent,1,decode('1234','hex'))""")
        for changes in ({"gen": 2}, {"gen": 1, "binding": uuid4()}):
            with pytest.raises(DBAPIError), db.begin_nested():
                db.execute(checkpoint, {**params, **changes})
        db.execute(checkpoint, {**params, "gen": 1})
        inbox = text("""INSERT INTO app.webhook_events
          (tenant_id,binding_id,external_event_id,event_type,verification_digest,verified_at)
          VALUES (:tenant,:binding,'synthetic-event','test',:proof,clock_timestamp())""")
        db.execute(inbox, params)
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(inbox, params)
        outbox = text("""INSERT INTO app.event_outbox
          (tenant_id,binding_id,run_id,event_type,idempotency_key)
          VALUES (:tenant,:binding,:run,'test',:event)""")
        db.execute(outbox, params)
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(outbox, params)
        # Canonical changes/checkpoint/outbox are ordinary transactional writes:
        # a failure must roll back all proposed advancement/publication.
        with pytest.raises(RuntimeError), db.begin_nested():
            db.execute(
                text("UPDATE app.sync_checkpoints SET revision=2 WHERE tenant_id=:tenant"), params
            )
            db.execute(outbox, {**params, "event": uuid4()})
            raise RuntimeError("synthetic batch failure")
        assert (
            db.execute(
                text("SELECT revision FROM app.sync_checkpoints WHERE tenant_id=:tenant"), params
            ).scalar_one()
            == 1
        )
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.event_outbox WHERE tenant_id=:tenant AND event_version IS NULL"
                ),
                params,
            ).scalar_one()
            == 1
        )


async def test_revocation_waits_for_source_lock_and_then_denies(
    ledger, substrate, migration_engine
):
    factory, actor, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        await context.session.execute(
            text("SELECT app.provider_lock_source(:binding,1,1,1)"), substrate
        )

        def revoke():
            with migration_engine.begin() as db:
                db.execute(text("SET LOCAL lock_timeout='150ms'"))
                db.execute(
                    text(
                        "UPDATE app.provider_source_bindings SET status='revoked',generation=2 WHERE id=:binding"
                    ),
                    substrate,
                )

        with pytest.raises(DBAPIError):
            await asyncio.to_thread(revoke)
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.provider_source_bindings SET status='revoked',generation=2 WHERE id=:binding"
            ),
            substrate,
        )
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(
                text(
                    "UPDATE app.provider_source_bindings SET status='verified',generation=3 WHERE id=:binding"
                ),
                substrate,
            )
    async with tenant_transaction(factory, actor) as context:
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.provider_source_bindings"))
        ).scalar_one() == 0
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.provider_lock_source(:binding,2,1,1)"), substrate
                )


async def test_sandbox_metadata_does_not_enable_synthetic_processing(
    ledger, substrate, migration_engine
):
    factory, actor, *_ = ledger
    with migration_engine.begin() as db:
        # Identity cannot be switched in place, even by the migration role.
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(
                text(
                    "UPDATE app.provider_configurations SET adapter='quiltt',environment='sandbox',generation=2 WHERE id=:cfg"
                ),
                substrate,
            )
        sandbox = {**substrate, "cfg": uuid4(), "profile": uuid4(), "binding": uuid4()}
        db.execute(
            text("""INSERT INTO app.provider_configurations
            (id,tenant_id,adapter,environment,configuration_ref,status)
            VALUES (:cfg,:tenant,'quiltt','sandbox','sandbox_fixture','active')"""),
            sandbox,
        )
        db.execute(
            text("""INSERT INTO app.provider_profiles
            (id,tenant_id,configuration_id,authorized_user_id,external_id)
            VALUES (:profile,:tenant,:cfg,:actor,'synthetic-sandbox-profile')"""),
            sandbox,
        )
        db.execute(
            text("""INSERT INTO app.provider_source_bindings
            (id,tenant_id,workspace_id,connection_id,configuration_id,profile_id,external_connection_id,status,proof_digest)
            VALUES (:binding,:tenant,:ws,:connection,:cfg,:profile,'synthetic-sandbox-source','verified',:proof)"""),
            sandbox,
        )
        db.execute(
            text(
                "UPDATE app.provider_configurations SET status='disabled',generation=2 WHERE id=:cfg"
            ),
            substrate,
        )
    async with tenant_transaction(factory, actor) as context:
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.provider_lock_source(:binding,1,1,1)"), sandbox
                )
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.provider_lock_source(:binding,1,1,1)"), substrate
                )


async def test_identical_actor_in_other_tenant_cannot_resolve_source(
    ledger, substrate, second_tenant
):
    _, actor, *_ = ledger
    other_factory, *_ = second_tenant
    async with tenant_transaction(other_factory, actor) as context:
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.provider_source_bindings"))
        ).scalar_one() == 0
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.provider_lock_source(:binding,1,1,1)"), substrate
                )


async def test_independent_banking_and_enrichment_routes_keep_canonical_account(
    substrate, migration_engine
):
    with migration_engine.begin() as db:
        alternate = {**substrate, "binding": uuid4(), "cfg": uuid4(), "profile": uuid4()}
        db.execute(
            text("""INSERT INTO app.provider_configurations
            (id,tenant_id,adapter,environment,configuration_ref,status)
            VALUES (:cfg,:tenant,'quiltt','sandbox','alternate_sandbox','active')"""),
            alternate,
        )
        db.execute(
            text("""INSERT INTO app.provider_profiles
            (id,tenant_id,configuration_id,authorized_user_id,external_id)
            VALUES (:profile,:tenant,:cfg,:actor,'synthetic-alternate-profile')"""),
            alternate,
        )
        db.execute(
            text("""INSERT INTO app.provider_source_bindings
            (id,tenant_id,workspace_id,connection_id,configuration_id,profile_id,external_connection_id,status,proof_digest)
            VALUES (:binding,:tenant,:ws,:connection,:cfg,:profile,'synthetic-alternate','verified',:proof)"""),
            alternate,
        )
        db.execute(
            text("""INSERT INTO app.account_external_refs
            (tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest)
            VALUES (:tenant,:ws,:connection,:binding,:account,'alternate-account',:proof)"""),
            alternate,
        )
        route(db, substrate)
        route(
            db,
            substrate,
            revision=2,
            mode="external",
            enricher=None,
            enrichment_config=alternate["cfg"],
            approved=True,
            upstream=False,
        )
        # New route revisions can compose sources, never edit the old route.
        db.execute(
            text("""INSERT INTO app.provider_route_revisions
            (tenant_id,workspace_id,binding_id,account_id,revision,accounts_binding_id,
             balances_binding_id,transactions_binding_id,enrichment_mode)
            VALUES (:tenant,:ws,:binding,:account,3,:binding,:other,:binding,'none')"""),
            {**substrate, "other": alternate["binding"]},
        )
        assert (
            db.execute(
                text("SELECT count(*) FROM app.accounts WHERE tenant_id=:tenant AND id=:account"),
                substrate,
            ).scalar_one()
            == 1
        )
        assert (
            db.execute(
                text("SELECT count(*) FROM app.provider_route_revisions WHERE tenant_id=:tenant"),
                substrate,
            ).scalar_one()
            == 3
        )
        # Different source cursors remain distinct; no reuse or canonical rename.
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.account_external_refs WHERE tenant_id=:tenant AND account_id=:account"
                ),
                substrate,
            ).scalar_one()
            == 2
        )


@pytest.mark.parametrize("target", ["profile", "configuration", "consent"])
async def test_related_revocation_serializes_with_source_lock(
    ledger, substrate, migration_engine, target
):
    factory, actor, *_ = ledger
    statements = {
        "profile": "UPDATE app.provider_profiles SET status='revoked',generation=2 WHERE id=:profile",
        "configuration": "UPDATE app.provider_configurations SET status='revoked',generation=2 WHERE id=:cfg",
        "consent": "UPDATE app.consents SET revoked_at=clock_timestamp(),revision=revision+1 WHERE tenant_id=:tenant AND workspace_id=:ws AND purpose='financial_data' AND revoked_at IS NULL",
    }
    async with tenant_transaction(factory, actor) as context:
        await context.session.execute(
            text("SELECT app.provider_lock_source(:binding,1,1,1)"), substrate
        )

        def revoke():
            with migration_engine.begin() as db:
                db.execute(text("SET LOCAL lock_timeout='150ms'"))
                db.execute(text(statements[target]), substrate)

        with pytest.raises(DBAPIError):
            await asyncio.to_thread(revoke)
    with migration_engine.begin() as db:
        db.execute(text(statements[target]), substrate)
    async with tenant_transaction(factory, actor) as context:
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.provider_lock_source(:binding,1,1,1)"), substrate
                )


async def test_staged_binding_needs_proof_and_lifecycle_audit(substrate, migration_engine):
    candidate = {**substrate, "binding": uuid4()}
    with migration_engine.begin() as db:
        db.execute(
            text("""INSERT INTO app.provider_source_bindings
              (id,tenant_id,workspace_id,connection_id,configuration_id,profile_id,external_connection_id)
              VALUES (:binding,:tenant,:ws,:connection,:cfg,:profile,'synthetic-staged')"""),
            candidate,
        )
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(
                text(
                    "UPDATE app.provider_source_bindings SET status='verified',generation=2 WHERE id=:binding"
                ),
                candidate,
            )
        db.execute(
            text(
                "UPDATE app.provider_source_bindings SET status='verified',generation=2,proof_digest=:proof WHERE id=:binding"
            ),
            candidate,
        )
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(
                text(
                    "UPDATE app.provider_source_bindings SET generation=3,proof_digest=:changed WHERE id=:binding"
                ),
                {**candidate, "changed": "b" * 64},
            )
        # Only successful maintenance changes are audited; no provider payload.
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.security_audit_events WHERE tenant_id=:tenant AND target_id=:binding AND action='provider_binding_changed' AND actor_kind='operator' AND actor_user_id IS NULL"
                ),
                candidate,
            ).scalar_one()
            == 2
        )


async def test_readiness_unknowns_and_projection_revision_are_explicit(substrate, migration_engine):
    with migration_engine.begin() as db:
        db.execute(
            text("""INSERT INTO app.source_readiness(tenant_id,binding_id,revision,reason_code)
            VALUES (:tenant,:binding,1,'not_observed')"""),
            substrate,
        )
        assert db.execute(
            text(
                "SELECT completeness,history_start,history_end,last_observed_at FROM app.source_readiness WHERE tenant_id=:tenant"
            ),
            substrate,
        ).one() == ("unknown", None, None, None)
        for sql in (
            "UPDATE app.source_readiness SET revision=2,completeness='complete' WHERE tenant_id=:tenant",
            "UPDATE app.source_readiness SET revision=2,history_start='2026-12-05',history_end='2026-12-01' WHERE tenant_id=:tenant",
            "UPDATE app.source_readiness SET reason_code='unchanged_revision' WHERE tenant_id=:tenant",
        ):
            with pytest.raises(DBAPIError), db.begin_nested():
                db.execute(text(sql), substrate)


async def test_reenable_does_not_resurrect_old_configuration_or_profile_snapshot(
    ledger, substrate, migration_engine
):
    factory, actor, *_ = ledger
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.provider_configurations SET status='disabled',generation=2 WHERE id=:cfg"
            ),
            substrate,
        )
        db.execute(
            text(
                "UPDATE app.provider_configurations SET status='active',generation=3 WHERE id=:cfg"
            ),
            substrate,
        )
        db.execute(
            text("UPDATE app.provider_profiles SET generation=2 WHERE id=:profile"), substrate
        )
    async with tenant_transaction(factory, actor) as context:
        for profile_gen, config_gen in ((1, 1), (1, 3), (2, 1), (None, 3), (2, None)):
            with pytest.raises(DBAPIError):
                async with context.session.begin_nested():
                    await context.session.execute(
                        text("SELECT app.provider_lock_source(:binding,1,:pg,:cg)"),
                        {**substrate, "pg": profile_gen, "cg": config_gen},
                    )
        await context.session.execute(
            text("SELECT app.provider_lock_source(:binding,1,2,3)"), substrate
        )


async def test_enrichment_only_configuration_needs_no_fake_profile_or_bank_connection(
    ledger, substrate, migration_engine
):
    factory, actor, *_ = ledger
    params = {**substrate, "processor": uuid4()}
    with migration_engine.begin() as db:
        db.execute(
            text("""INSERT INTO app.provider_configurations
            (id,tenant_id,adapter,environment,configuration_ref,status)
            VALUES (:processor,:tenant,'test_enricher','sandbox','processor_only','active')"""),
            params,
        )
        route(
            db,
            params,
            mode="external",
            enricher=None,
            enrichment_config=params["processor"],
            approved=True,
            upstream=False,
        )
        db.execute(
            text("""INSERT INTO app.transaction_enrichments
            (tenant_id,workspace_id,binding_id,account_id,configuration_id,transaction_id,
             source_revision,route_revision,result_revision,status)
            VALUES (:tenant,:ws,:binding,:account,:processor,:tx,1,1,1,'pending')"""),
            params,
        )
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.provider_profiles WHERE configuration_id=:processor"
                ),
                params,
            ).scalar_one()
            == 0
        )
        with pytest.raises(DBAPIError), db.begin_nested():
            route(db, params, revision=2, enrichment_config=params["processor"])
    async with tenant_transaction(factory, actor) as context:
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.provider_route_revisions"))
        ).scalar_one() == 1
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.provider_configurations SET status='disabled',generation=2 WHERE id=:processor"
            ),
            params,
        )
    async with tenant_transaction(factory, actor) as context:
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.provider_route_revisions"))
        ).scalar_one() == 0
