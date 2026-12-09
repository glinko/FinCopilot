"""P2-04 real privacy-worker/export integration, without new sharing authority."""

import asyncio
import json
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import economic_relationships as economic
from fincopilot_api.privacy_worker_guard import install_worker_guard
from fincopilot_api.worker.privacy import execute_hint
from fincopilot_api.worker.store import database
from fincopilot_api.workspace_authorization import resolve_scope
from sqlalchemy import text
from test_analytics_races import run_fenced_read
from test_analytics_scope import add_source
from test_attribution import decide, expense
from test_attribution import reviewed as reviewed
from test_economic_relationship_invariants import decision, proposal
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import imported
from test_finance import ledger as ledger
from test_privacy import clear_financial_consent
from test_privacy_lifecycle import action_for, claim, finish, request_job
from test_privacy_lifecycle import lifecycle_http as lifecycle_http
from test_privacy_lifecycle import lifecycle_worker as lifecycle_worker

pytestmark = pytest.mark.integration


async def test_owner_export_merges_economic_and_purpose_history_without_keyset_loss(
    economic_ledger, reviewed, lifecycle_http, lifecycle_worker, lifecycle_control, migration_engine
):
    """More than25 actual history rows exercise section7's merged continuation."""
    ledger = economic_ledger
    await expense(ledger, reviewed)
    await decide(ledger, reviewed, purpose="personal", state="rejected")
    # Re-key only two actual synthetic review receipts under the existing
    # maintenance role. Source facts/decisions and append-only UPDATE guards
    # stay intact. Bare UUIDs must fall on BOTH sides of the economic: prefix.
    purpose_ids = {str(UUID(prefix + uuid4().hex[1:])) for prefix in ("0", "f")}
    assert min(purpose_ids) < "economic:" < max(purpose_ids)
    with migration_engine.begin() as db:
        actual = db.scalars(
            text(
                "SELECT to_jsonb(p) FROM app.purpose_reviews p WHERE tenant_id=:tenant AND transaction_id=:id ORDER BY revision"
            ),
            {"tenant": ledger[3].tenant_id, "id": reviewed.id},
        ).all()
        assert len(actual) == 2
        db.execute(
            text("DELETE FROM app.purpose_reviews WHERE tenant_id=:tenant AND transaction_id=:id"),
            {"tenant": ledger[3].tenant_id, "id": reviewed.id},
        )
        for value, identity in zip(actual, sorted(purpose_ids), strict=True):
            db.execute(
                text(
                    "INSERT INTO app.purpose_reviews SELECT * FROM jsonb_populate_record(NULL::app.purpose_reviews,CAST(:value AS jsonb))"
                ),
                {"value": json.dumps({**value, "id": identity})},
            )
    expected = set()
    for index in range(2):
        refund = await imported(ledger, "economic-export-refund-" + str(index), 1000)
        row = await proposal(ledger, reviewed, refund, 1000)
        for step in range(14):
            row = await decision(ledger, row, "rejected" if step % 2 == 0 else "confirmed")
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            history = await economic.history(
                context, await resolve_scope(context, "workspace", [ledger[3].id]), row.id
            )
        assert len(history.items) == 15
        expected.update((str(row.id), item["revision"], item["state"]) for item in history.items)
    assert len(expected) == 30
    headers, job, _ = await request_job(lifecycle_http, ledger)
    hint = await claim(ledger, job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "ready"
    client, *_ = lifecycle_http
    response = await client.get(f"/api/v1/privacy/jobs/{job['id']}/download", headers=headers)
    assert response.status_code == 200
    rows = [json.loads(line) for line in response.text.splitlines()]
    exported = [row for row in rows if row["record_type"] == "economic_relationship_revision"]
    assert len(exported) == 30
    assert {(row["relationship_id"], row["revision"], row["state"]) for row in exported} == expected
    assert len({row["id"] for row in exported}) == 30
    assert all(row["matched_amount_minor"] == "1000" for row in exported)
    assert {row["id"] for row in rows if row["record_type"] == "purpose_review"} == purpose_ids
    assert not any(
        {"source_token", "target_token", "authority_revision", "external_id"} & set(row)
        for row in exported
    )


async def test_erasure_drains_economic_receipts_in_bounded_batches_before_source_rows(
    economic_ledger, lifecycle_http, lifecycle_worker, lifecycle_control, migration_engine
):
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-erase-purchase", -10000)
    refund = await imported(ledger, "economic-erase-refund", 1000)
    row = await proposal(ledger, purchase, refund, 1000)
    # Real idempotency receipts, not fabricated rows: one proposal per request.
    for _ in range(129):
        repeated = await proposal(ledger, purchase, refund, 1000)
        assert repeated.id == row.id
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    headers, job, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
    hint = await claim(ledger, job["id"])
    assert (
        await asyncio.to_thread(execute_hint, lifecycle_worker, lifecycle_control, hint)
        == "continue"
    )
    with migration_engine.connect() as db:
        counts = [
            db.scalar(
                text(f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            for table in (
                "economic_relationship_requests",
                "economic_relationship_history",
                "economic_relationships",
            )
        ]
        assert counts == [2, 1, 1]
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.transactions WHERE id IN(:source,:target)"),
                {"source": purchase.id, "target": refund.id},
            )
            == 2
        )
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "waiting_backup"
    client, *_ = lifecycle_http
    result = (await client.get(f"/api/v1/privacy/jobs/{job['id']}", headers=headers)).json()
    assert {row["name"]: row["state"] for row in result["stages"]} == {
        "processing": "confirmed",
        "local": "confirmed",
        "external": "not_applicable",
        "backup": "manual_action",
    }
    with migration_engine.connect() as db:
        for table in (
            "economic_relationship_requests",
            "economic_relationship_history",
            "economic_relationships",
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
                text("SELECT count(*) FROM app.transactions WHERE id IN(:source,:target)"),
                {"source": purchase.id, "target": refund.id},
            )
            == 0
        )


async def test_cross_workspace_erasure_removes_derived_links_preserves_other_bank_and_invalidates_export(
    economic_ledger, lifecycle_http, lifecycle_worker, lifecycle_control, migration_engine
):
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-cross-purchase", -10000)
    _, refund = await add_source(ledger, ledger[1], ledger[4], "economic-cross-refund", 1000)
    _, other_purchase = await add_source(
        ledger, ledger[1], ledger[4], "economic-retained-purchase", -5000
    )
    _, other_refund = await add_source(
        ledger, ledger[1], ledger[4], "economic-retained-refund", 500
    )
    relationships = []
    for source, target, amount in (
        (purchase, refund, "1000"),
        (other_purchase, other_refund, "500"),
    ):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await resolve_scope(context, "unified", [ledger[3].id, ledger[4].id])
            proof = await economic.snapshot(context, scope, source.id, target.id)
            relationships.append(
                await economic.propose(
                    context,
                    scope,
                    economic.RelationshipDraft(
                        kind="refund",
                        source_id=source.id,
                        target_id=target.id,
                        matched_amount_minor=amount,
                        currency="USD",
                        evidence_revision=proof.evidence_revision,
                    ),
                    uuid4(),
                )
            )
    business_export = action_for(
        ledger, scope={"kind": "workspace", "workspace_id": str(ledger[4].id)}
    )
    headers, export, _ = await request_job(lifecycle_http, ledger, business_export)
    export_hint = await claim(ledger, export["id"])
    assert await finish(lifecycle_worker, lifecycle_control, export_hint) == "ready"
    client, *_ = lifecycle_http
    download = f"/api/v1/privacy/jobs/{export['id']}/download"
    assert (await client.get(download, headers=headers)).status_code == 200
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    assert (await client.get(download, headers=headers)).status_code == 404
    headers, deletion, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
    deletion_hint = await claim(ledger, deletion["id"])
    assert await finish(lifecycle_worker, lifecycle_control, deletion_hint) == "waiting_backup"
    assert (await client.get(download, headers=headers)).status_code == 404
    with migration_engine.connect() as db:
        for table in (
            "economic_relationship_requests",
            "economic_relationship_history",
            "economic_relationships",
        ):
            column = "id" if table == "economic_relationships" else "relationship_id"
            assert (
                db.scalar(
                    text(f"SELECT count(*) FROM app.{table} WHERE {column}=:id"),
                    {"id": relationships[0].id},
                )
                == 0
            )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.economic_relationships WHERE id=:id"),
                {"id": relationships[1].id},
            )
            == 1
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.transactions WHERE id=:id"), {"id": purchase.id}
            )
            == 0
        )
        for kept in (refund, other_purchase, other_refund):
            actual = db.scalar(
                text("SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id"),
                {"id": kept.id},
            )
            assert actual == kept.facts.normalized().amount_minor
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[4].id])
        assert (await economic.get(context, scope, relationships[1].id)).state == "candidate"


async def test_cross_workspace_export_rechecks_other_endpoint_after_revoke(
    economic_ledger, lifecycle_http, lifecycle_worker, lifecycle_control
):
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-cross-export-purchase", -10000)
    _, refund = await add_source(ledger, ledger[1], ledger[4], "economic-cross-export-refund", 1000)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", [ledger[3].id, ledger[4].id])
        proof = await economic.snapshot(context, scope, purchase.id, refund.id)
        await economic.propose(
            context,
            scope,
            economic.RelationshipDraft(
                kind="refund",
                source_id=purchase.id,
                target_id=refund.id,
                matched_amount_minor="1000",
                currency="USD",
                evidence_revision=proof.evidence_revision,
            ),
            uuid4(),
        )
    headers, job, _ = await request_job(lifecycle_http, ledger)
    hint = await claim(ledger, job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "ready"
    client, *_ = lifecycle_http
    assert (
        await client.get(f"/api/v1/privacy/jobs/{job['id']}/download", headers=headers)
    ).status_code == 200
    await clear_financial_consent(ledger[0], ledger[1], ledger[4].id)
    assert (
        await client.get(f"/api/v1/privacy/jobs/{job['id']}/download", headers=headers)
    ).status_code == 404


async def test_actual_export_read_fences_new_cross_workspace_relationship_then_cancels_old_proof(
    economic_ledger, lifecycle_http, lifecycle_worker, lifecycle_control, migration_engine
):
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-export-race-purchase", -10000)
    _, refund = await add_source(ledger, ledger[1], ledger[4], "economic-export-race-refund", 1000)
    headers, job, _ = await request_job(lifecycle_http, ledger)
    hint = await claim(ledger, job["id"])
    worker = database(lifecycle_worker)
    install_worker_guard(worker, lifecycle_control, lifecycle_worker.instance_id)

    async def reader(captured, entered, release):
        # Use the registered restricted principal's actual export path, not an
        # admin simulation of proof or an elapsed-time scheduling assertion.
        with worker.begin() as db:
            captured["reader_pid"] = db.scalar(text("SELECT pg_backend_pid()"))
            value = db.scalar(
                text("SELECT worker.privacy_export_read(:principal,:tenant,:job,:claim)"),
                {
                    "principal": lifecycle_worker.principal_id,
                    "tenant": hint.tenant_id,
                    "job": hint.job_id,
                    "claim": hint.claim_id,
                },
            )
            assert "terminal" not in value
            entered.set()
            await release.wait()

    async def writer(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await resolve_scope(context, "unified", [ledger[3].id, ledger[4].id])
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            proof = await economic.snapshot(context, scope, purchase.id, refund.id)
            result = await economic.propose(
                context,
                scope,
                economic.RelationshipDraft(
                    kind="refund",
                    source_id=purchase.id,
                    target_id=refund.id,
                    matched_amount_minor="1000",
                    currency="USD",
                    evidence_revision=proof.evidence_revision,
                ),
                uuid4(),
            )
            captured["relationship"] = result.id

    try:
        captured = await run_fenced_read(reader, writer, migration_engine)
    finally:
        worker.dispose()
    assert captured["relationship"] is not None
    assert (
        await asyncio.to_thread(execute_hint, lifecycle_worker, lifecycle_control, hint)
        == "cancelled"
    )
    client, *_ = lifecycle_http
    assert (
        await client.get(f"/api/v1/privacy/jobs/{job['id']}/download", headers=headers)
    ).status_code == 404
