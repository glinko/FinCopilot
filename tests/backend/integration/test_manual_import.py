"""Actual restricted manual writers, duplicate review, privacy and BFF boundaries."""

import asyncio
import json
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import manual_import, privacy
from fincopilot_api.manual_import_contracts import (
    CsvConfirmRequest,
    CsvPreviewRequest,
    ManualAccountCreate,
)
from fincopilot_api.tenancy import verified_tenant_transaction
from fincopilot_api.worker.privacy import execute_hint
from fincopilot_financial_domain.errors import FinancialConflict, FinancialValidation
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import ledger as ledger
from test_privacy_lifecycle import claim, finish, request_job
from test_privacy_lifecycle import lifecycle_http as lifecycle_http
from test_privacy_lifecycle import lifecycle_worker as lifecycle_worker

pytestmark = pytest.mark.integration
MAPPING = {
    "sign": "debit_negative",
    "date_column": "date",
    "amount_column": "amount",
    "description_column": "description",
    "source_id_column": "id",
}
CSV = "date,description,amount,id\n2026-12-01,Synthetic store,-90071992547409.93,one\n2026-12-02,Synthetic income,20.01,two\n"


async def account(ledger, *, workspace=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await manual_import.create_account(
            context,
            ManualAccountCreate(
                workspace_id=workspace or ledger[3].id,
                request_id=uuid4(),
                name="Synthetic manual",
                currency="USD",
            ),
        )


def request(identity, *, content=CSV, mapping=None):
    return CsvPreviewRequest(account_id=identity, csv_text=content, mapping=mapping or MAPPING)


async def imported(ledger, value, *, expected=None, acknowledged=None, identity=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        before = expected or await manual_import.preview(context, value)
        return await manual_import.confirm(
            context,
            CsvConfirmRequest(
                **value.model_dump(),
                request_id=identity or uuid4(),
                confirmed=True,
                preview_digest=before.digest,
                acknowledged_rows=before.requires_acknowledgment
                if acknowledged is None
                else acknowledged,
            ),
        )


async def test_manual_stable_identity_replay_and_exact_financial_events(ledger, migration_engine):
    current = await account(ledger)
    assert current.provider == "manual"
    # Replacing this established gateway entrypoint must preserve its app ACL,
    # while its implementation predecessor remains inaccessible to callers.
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert await context.session.scalar(text("SELECT current_user")) == "fincopilot_app"
        assert (
            await context.session.execute(
                text(
                    "SELECT has_function_privilege(current_user,"
                    "'app.lifecycle_require_acquisition(uuid)','EXECUTE'),"
                    "has_function_privilege(current_user,"
                    "'app.lifecycle_require_acquisition_pre_manual(uuid)','EXECUTE')"
                )
            )
        ).one() == (True, False)
        # The previous Mock source still passes acquisition through this port.
        await context.session.execute(
            text("SELECT app.lifecycle_require_acquisition(:id)"), {"id": ledger[7].id}
        )
    with pytest.raises(DBAPIError) as private:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.execute(
                text("SELECT app.lifecycle_require_acquisition_pre_manual(:id)"),
                {"id": ledger[7].id},
            )
    assert private.value.orig.sqlstate == "42501"
    with pytest.raises(DBAPIError) as foreign:
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await context.session.execute(
                text("SELECT app.lifecycle_require_acquisition(:id)"),
                {"id": current.connection_id},
            )
    assert foreign.value.orig.sqlstate == "42501"
    value = request(current.id)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        preview = await manual_import.preview(context, value)
    assert not preview.issues and preview.rows[0].amount_minor == "-9007199254740993"
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.transactions WHERE account_id=:id"),
                {"id": current.id},
            )
            == 0
        )
    identity = uuid4()
    receipt = await imported(ledger, value, expected=preview, identity=identity)
    assert receipt.created == 2 and receipt.unchanged == 0
    assert await imported(ledger, value, expected=preview, identity=identity) == receipt
    later = await imported(ledger, value)
    assert (
        later.transactions == receipt.transactions and later.created == 0 and later.unchanged == 2
    )
    with migration_engine.connect() as db:
        assert db.execute(
            text(
                "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=ANY(:ids) ORDER BY amount_minor"
            ),
            {"ids": receipt.transactions},
        ).scalars().all() == [-9007199254740993, 2001]
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.event_outbox WHERE aggregate_id=ANY(:ids) AND event_type='transaction.created'"
                ),
                {"ids": receipt.transactions},
            )
            == 2
        )
        assert (
            db.scalar(
                text(
                    "SELECT bool_and(authorization_proof IS NOT NULL) FROM app.event_outbox WHERE aggregate_id=ANY(:ids) AND event_type='transaction.created'"
                ),
                {"ids": receipt.transactions},
            )
            is True
        )
    changed = value.model_copy(update={"csv_text": CSV.replace("20.01", "20.02")})
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        preview = await manual_import.preview(context, changed)
    assert [issue.reason for issue in preview.issues] == ["source_id_conflict"]
    with pytest.raises(FinancialValidation):
        await imported(ledger, changed, expected=preview)


async def test_identical_purchases_without_ids_require_review_and_stay_distinct(
    ledger, migration_engine
):
    current = await account(ledger)
    content = "date,description,amount\n2026-12-01,Same shop,-1.00\n2026-12-01,Same shop,-1.00\n"
    value = request(
        current.id,
        content=content,
        mapping={k: v for k, v in MAPPING.items() if k != "source_id_column"},
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        preview = await manual_import.preview(context, value)
    assert preview.requires_acknowledgment == [1, 2]
    with pytest.raises(FinancialConflict):
        await imported(ledger, value, expected=preview, acknowledged=[])
    receipt = await imported(ledger, value, expected=preview)
    assert receipt.created == 2 and len(set(receipt.transactions)) == 2
    with migration_engine.connect() as db:
        assert db.scalar(
            text(
                "SELECT review->'acknowledged_rows' FROM app.manual_import_batches WHERE account_id=:account AND request_id=:request"
            ),
            {"account": current.id, "request": receipt.request_id},
        ) == [1, 2]
    with pytest.raises(FinancialConflict):
        await imported(ledger, value, expected=preview)
    again = await imported(ledger, value)
    assert again.created == 2 and not set(again.transactions).intersection(receipt.transactions)


async def test_foreign_owner_provider_account_and_revocation_cannot_import(
    ledger, migration_engine
):
    current = await account(ledger)
    value = request(current.id)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        old_preview = await manual_import.preview(context, value)
    for actor, identity in ((ledger[2], current.id), (ledger[1], ledger[8].id)):
        with pytest.raises(DBAPIError) as denied:
            async with tenant_transaction(ledger[0], actor) as context:
                await manual_import.preview(context, request(identity))
        assert denied.value.orig.sqlstate == "42501"
    # Tenant administration and membership in another actual tenant confer no
    # source rights. Both negatives use the real restricted app connection.
    other_tenant = uuid4()
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.tenant_memberships SET role='tenant_admin' WHERE tenant_id=:tenant AND user_id=:actor"
            ),
            {"tenant": ledger[3].tenant_id, "actor": ledger[2].id},
        )
        db.execute(
            text(
                "INSERT INTO app.tenants(id,slug,display_name) VALUES(:id,:slug,'Synthetic manual isolation')"
            ),
            {"id": other_tenant, "slug": "manual-" + other_tenant.hex},
        )
        db.execute(
            text(
                "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES(:tenant,:actor,'tenant_user')"
            ),
            {"tenant": other_tenant, "actor": ledger[2].id},
        )
    try:
        for tenant in (ledger[3].tenant_id, other_tenant):
            with pytest.raises(DBAPIError) as denied:
                async with verified_tenant_transaction(ledger[0], ledger[2], tenant) as context:
                    await manual_import.preview(context, request(current.id))
            assert denied.value.orig.sqlstate == "42501"
    finally:
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.tenant_memberships WHERE tenant_id=:id"), {"id": other_tenant}
            )
            db.execute(text("DELETE FROM app.tenants WHERE id=:id"), {"id": other_tenant})
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consents = await privacy.list_consents(context)
        await privacy.revoke(
            context, next(item.id for item in consents if item.purpose == "financial_data")
        )
    with pytest.raises(DBAPIError) as denied:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await manual_import.preview(context, request(current.id))
    assert denied.value.orig.sqlstate == "42501"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[3].id, "financial_data", privacy.POLICY_VERSION)
    with pytest.raises(FinancialConflict):
        await imported(ledger, value, expected=old_preview)


async def test_concurrent_same_request_commits_once_and_account_payload_is_cas(
    ledger, migration_engine
):
    current = await account(ledger)
    value = request(current.id)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        before = await manual_import.preview(context, value)
    identity = uuid4()
    first, second = await asyncio.gather(
        imported(ledger, value, expected=before, identity=identity),
        imported(ledger, value, expected=before, identity=identity),
    )
    assert first == second and first.created == 2
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.transactions WHERE account_id=:id"),
                {"id": current.id},
            )
            == 2
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.manual_import_batches WHERE account_id=:id"),
                {"id": current.id},
            )
            == 1
        )
    with pytest.raises(DBAPIError) as denied:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await manual_import.confirm(
                context,
                CsvConfirmRequest(
                    **value.model_copy(
                        update={"csv_text": CSV.replace("20.01", "20.02")}
                    ).model_dump(),
                    request_id=identity,
                    confirmed=True,
                    preview_digest=before.digest,
                    acknowledged_rows=[],
                ),
            )
    assert denied.value.orig.sqlstate == "40001"


async def test_actual_bff_manual_endpoints_reject_wrong_tenant_and_validate_stream(
    lifecycle_http, ledger
):
    client, login, *_ = lifecycle_http
    headers = await login(ledger[1])
    response = await client.post(
        "/api/v1/manual/accounts",
        headers=headers,
        json={
            "workspace_id": str(ledger[3].id),
            "request_id": str(uuid4()),
            "name": "Synthetic UI manual",
            "currency": "USD",
        },
    )
    assert response.status_code == 201
    value = request(response.json()["id"])
    preview = await client.post(
        "/api/v1/manual/csv/preview", headers=headers, json=value.model_dump(mode="json")
    )
    assert preview.status_code == 200
    assert (
        await client.post(
            "/api/v1/manual/csv/preview",
            headers={**headers, "X-Tenant-Id": str(uuid4())},
            json=value.model_dump(mode="json"),
        )
    ).status_code in {404, 409}
    rejected = await client.post(
        "/api/v1/manual/csv/confirm",
        headers={**headers, "X-CSRF-Token": "f" * 64},
        json={
            **value.model_dump(mode="json"),
            "request_id": str(uuid4()),
            "preview_digest": preview.json()["digest"],
            "confirmed": True,
            "acknowledged_rows": [],
        },
    )
    assert rejected.status_code == 403
    response = await client.post(
        "/api/v1/manual/csv/confirm",
        headers=headers,
        json={
            **value.model_dump(mode="json"),
            "request_id": str(uuid4()),
            "preview_digest": preview.json()["digest"],
            "confirmed": True,
            "acknowledged_rows": [],
        },
    )
    assert response.status_code == 200 and response.json()["created"] == 2


async def test_manual_provenance_export_and_erasure_follow_existing_privacy(
    lifecycle_http, lifecycle_worker, lifecycle_control, ledger, migration_engine
):
    current = await account(ledger)
    receipt = await imported(ledger, request(current.id))
    headers, export, _ = await request_job(lifecycle_http, ledger)
    hint = await claim(ledger, export["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "ready"
    downloaded = await lifecycle_http[0].get(
        f"/api/v1/privacy/jobs/{export['id']}/download", headers=headers
    )
    assert downloaded.status_code == 200
    records = [json.loads(line) for line in downloaded.content.splitlines()]
    versions = [row for row in records if row.get("record_type") == "manual_version"]
    assert len(versions) == 2 and all(row["source_kind"] == "manual_csv" for row in versions)
    assert versions[0]["amount_minor"] in {"-9007199254740993", "2001"}
    assert all("source_hash" not in row for row in versions)
    _, deletion, _ = await request_job(
        lifecycle_http,
        ledger,
        {
            "kind": "delete",
            "scope": {"kind": "workspace", "workspace_id": str(ledger[3].id)},
            "request_id": str(uuid4()),
        },
    )
    assert (
        await finish(lifecycle_worker, lifecycle_control, await claim(ledger, deletion["id"]))
        == "waiting_backup"
    )
    with migration_engine.connect() as db:
        for table in ("manual_import_rows", "manual_import_batches"):
            assert (
                db.scalar(
                    text(f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )
                == 0
            )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.transactions WHERE id=ANY(:ids)"),
                {"ids": receipt.transactions},
            )
            == 0
        )


async def test_privacy_erases_receipts_in_128_row_steps_and_preserves_other_scope(
    lifecycle_http, lifecycle_worker, lifecycle_control, ledger, migration_engine
):
    current = await account(ledger)
    receipt = await imported(ledger, request(current.id))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[4].id, "financial_data", privacy.POLICY_VERSION)
    other = await account(ledger, workspace=ledger[4].id)
    other_receipt = await imported(ledger, request(other.id))
    # Finite synthetic receipt fixture, not a claim that300 imports ran. All
    # erasure calls below use the real registered worker/job/current authority.
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.manual_import_batches(tenant_id,workspace_id,account_id,request_id,actor_id,input_digest,receipt) SELECT :tenant,:workspace,:account,gen_random_uuid(),:actor,repeat('b',64),'{}'::jsonb FROM generate_series(1,300)"
            ),
            {
                "tenant": current.tenant_id,
                "workspace": current.source_workspace_id,
                "account": current.id,
                "actor": ledger[1].id,
            },
        )
    _, job, _ = await request_job(
        lifecycle_http,
        ledger,
        {
            "kind": "delete",
            "scope": {"kind": "workspace", "workspace_id": str(ledger[3].id)},
            "request_id": str(uuid4()),
        },
    )
    hint = await claim(ledger, job["id"])
    assert (
        await asyncio.to_thread(execute_hint, lifecycle_worker, lifecycle_control, hint)
        == "continue"
    )
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.manual_import_batches WHERE account_id=:id"),
                {"id": current.id},
            )
            == 301 - 128
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.transactions WHERE id=ANY(:ids)"),
                {"ids": receipt.transactions},
            )
            == 2
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.manual_import_batches WHERE account_id=:id"),
                {"id": other.id},
            )
            == 1
        )
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "waiting_backup"
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.manual_import_batches WHERE account_id=:id"),
                {"id": current.id},
            )
            == 0
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.manual_import_rows WHERE account_id=:id"),
                {"id": current.id},
            )
            == 0
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.transactions WHERE id=ANY(:ids)"),
                {"ids": other_receipt.transactions},
            )
            == 2
        )
