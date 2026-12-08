"""Fixture-only committed cleanup of the exact owned canonical load source."""

from sqlalchemy import text

BATCH = 128
CHILDREN = {
    "allocation_sets": "source_workspace_id",
    "classifications": "source_workspace_id",
    "transaction_allocations": "source_workspace_id",
    "transaction_enrichments": "workspace_id",
    "sync_observations": "workspace_id",
    "transaction_external_refs": "workspace_id",
    "reconciliation_transaction_roots": "workspace_id",
    "reconciliation_observations": "workspace_id",
    "reconciliation_transaction_links": "workspace_id",
    "purpose_reviews": "workspace_id",
    "category_decisions": "workspace_id",
    "attribution_source_versions": "workspace_id",
    "business_projections": "workspace_id",
}


def bounded_cleanup(engine, tenant, workspace, namespace, instance, maximum):
    """No privacy/reset API, DDL, disabled trigger or non-demo database target."""
    assert type(maximum) is int and 0 < maximum <= 1000000
    values = {"tenant": tenant, "workspace": workspace, "namespace": namespace, "limit": BATCH}
    with engine.begin() as db:
        db.execute(text("SET LOCAL statement_timeout='1500ms'"))
        assert db.scalar(text("SELECT current_database()")) == "fincopilot_demo"
        assert tuple(
            db.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            ).one()
        ) == (
            "development",
            "synthetic",
            "fincopilot-dev",
            instance,
        )
        assert db.scalar(
            text("""SELECT EXISTS(SELECT 1 FROM app.workspaces w JOIN app.provider_namespaces n
          ON n.tenant_id=w.tenant_id WHERE w.tenant_id=:tenant AND w.id=:workspace AND n.id=:namespace
           AND n.provider='mock' AND n.environment='synthetic' AND n.configuration_ref='reviewed_fixture')"""),
            values,
        )
        # Reject any broader source or dependent graph instead of expanding this
        # private fixture cleanup into a general financial deletion mechanism.
        assert not db.scalar(
            text(
                "SELECT EXISTS(SELECT 1 FROM app.event_subscriptions WHERE tenant_id=:tenant AND workspace_id=:workspace)"
            ),
            values,
        )
        for table, column in CHILDREN.items():
            assert not db.scalar(
                text(
                    f"SELECT EXISTS(SELECT 1 FROM app.{table} WHERE tenant_id=:tenant AND {column}=:workspace)"
                ),
                values,
            )

    # Remove only this source's existing transaction envelopes by an indexed
    # tenant/id keyset. Keep streams until the genuine deletion trigger advances
    # their revision. No growing old-envelope set is scanned per source batch.
    after = None
    old_events = 0
    for _ in range((maximum + BATCH - 1) // BATCH + 1):
        with engine.begin() as db:
            db.execute(text("SET LOCAL statement_timeout='1500ms'"))
            following = "" if after is None else "AND e.id>CAST(:after AS uuid)"
            identifiers = db.scalars(
                text(f"""SELECT e.id FROM app.event_outbox e
              JOIN app.transactions t ON t.tenant_id=e.tenant_id AND t.id=e.aggregate_id
              JOIN app.accounts a ON a.tenant_id=t.tenant_id AND a.id=t.account_id
              JOIN app.connections c ON c.tenant_id=a.tenant_id AND c.id=a.connection_id
              WHERE e.tenant_id=:tenant AND e.workspace_id=:workspace AND e.event_version=1
               AND e.aggregate_type='transaction' AND t.source_workspace_id=:workspace
               AND t.provider='mock' AND t.external_id LIKE 'p125-load-%'
               AND c.provider_namespace_id=:namespace {following}
              ORDER BY e.id LIMIT :limit"""),
                {**values, "after": after},
            ).all()
            if not identifiers:
                break
            removed = db.execute(
                text(
                    "DELETE FROM app.event_outbox WHERE tenant_id=:tenant AND workspace_id=:workspace AND id=ANY(:ids)"
                ),
                {**values, "ids": identifiers},
            ).rowcount
            assert removed == len(identifiers)
            old_events += removed
            assert old_events <= maximum
            after = identifiers[-1]
    else:
        raise AssertionError("Bounded load envelope cleanup did not exhaust")

    removed_total = 0
    for _ in range((maximum + BATCH - 1) // BATCH + 1):
        with engine.begin() as db:
            db.execute(text("SET LOCAL statement_timeout='1500ms'"))
            sources = db.execute(
                text("""SELECT t.id,(t.provider='mock' AND t.external_id LIKE 'p125-load-%'
                 AND t.source_revision=1 AND t.active_allocation_set_id IS NULL AND t.effective_classification_id IS NULL
                 AND a.provider='mock' AND a.source_workspace_id=:workspace AND c.provider='mock'
                 AND c.workspace_id=:workspace AND c.provider_namespace_id=:namespace) AS valid
              FROM app.transactions t JOIN app.accounts a ON a.tenant_id=t.tenant_id AND a.id=t.account_id
               JOIN app.connections c ON c.tenant_id=a.tenant_id AND c.id=a.connection_id
              WHERE t.tenant_id=:tenant AND t.source_workspace_id=:workspace
              ORDER BY t.id LIMIT :limit FOR UPDATE OF t"""),
                values,
            ).all()
            if not sources:
                break
            assert all(row[1] is True for row in sources)
            identifiers = [row[0] for row in sources]
            batch = {**values, "ids": identifiers, "size": len(identifiers)}
            revisions = dict(
                db.execute(
                    text(
                        "SELECT aggregate_id,revision FROM app.event_streams WHERE tenant_id=:tenant AND aggregate_type='transaction' AND aggregate_id=ANY(:ids)"
                    ),
                    batch,
                ).all()
            )
            assert len(revisions) == len(identifiers) and set(revisions.values()) == {1}
            db.execute(text("SET CONSTRAINTS ALL DEFERRED"))
            assert db.execute(
                text(
                    "DELETE FROM app.transaction_versions WHERE tenant_id=:tenant AND source_workspace_id=:workspace AND transaction_id=ANY(:ids)"
                ),
                batch,
            ).rowcount == len(identifiers)
            assert db.execute(
                text(
                    "DELETE FROM app.transactions WHERE tenant_id=:tenant AND source_workspace_id=:workspace AND id=ANY(:ids)"
                ),
                batch,
            ).rowcount == len(identifiers)
            # These are the real statement-trigger emissions. The workspace-time
            # index reads newest envelopes; exact IDs/revisions/proof are checked
            # before deleting them through their indexed primary identities.
            emitted = db.execute(
                text("""SELECT id,aggregate_id,aggregate_revision,authorization_proof
              FROM app.event_outbox WHERE tenant_id=:tenant AND workspace_id=:workspace AND event_version=1
               AND aggregate_type='transaction' AND event_type='financial_data.deleted' AND aggregate_id=ANY(:ids)
              ORDER BY recorded_at DESC,id DESC LIMIT :size"""),
                batch,
            ).all()
            assert len(emitted) == len(identifiers)
            assert {row[1] for row in emitted} == set(identifiers)
            assert all(row[2] == revisions[row[1]] + 1 and row[3] is None for row in emitted)
            assert db.execute(
                text(
                    "DELETE FROM app.event_outbox WHERE tenant_id=:tenant AND workspace_id=:workspace AND id=ANY(:events)"
                ),
                {**batch, "events": [row[0] for row in emitted]},
            ).rowcount == len(identifiers)
            assert db.execute(
                text(
                    "DELETE FROM app.event_streams WHERE tenant_id=:tenant AND aggregate_type='transaction' AND aggregate_id=ANY(:ids)"
                ),
                batch,
            ).rowcount == len(identifiers)
            removed_total += len(identifiers)
            assert removed_total <= maximum
    else:
        raise AssertionError("Bounded load source cleanup did not exhaust")
    assert removed_total == old_events
    with engine.begin() as db:
        db.execute(text("SET LOCAL statement_timeout='1500ms'"))
        for table in ("transactions", "transaction_versions"):
            assert not db.scalar(
                text(
                    f"SELECT EXISTS(SELECT 1 FROM app.{table} WHERE tenant_id=:tenant AND source_workspace_id=:workspace)"
                ),
                values,
            )
        assert not db.scalar(
            text(
                "SELECT EXISTS(SELECT 1 FROM app.event_outbox WHERE tenant_id=:tenant AND workspace_id=:workspace AND aggregate_type='transaction')"
            ),
            values,
        )
