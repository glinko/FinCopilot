"""Mixed Phase2 lifecycle evidence through real restricted privacy-worker transactions."""

import json
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_invalidation as invalidation
from fincopilot_api import analytics_job_authority as authority
from fincopilot_api import finance, privacy
from fincopilot_api.presentation import PresentationChange, preference
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.models import AccountInput
from sqlalchemy import text
from test_analytics_jobs import analytics_service as analytics_service
from test_analytics_jobs import attempt, enroll, query
from test_analytics_rebuild import verify_target
from test_analytics_scope import add_source
from test_economic_contributions import contribution_ledger as contribution_ledger
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import imported
from test_finance import ledger as ledger
from test_insight_rules import dismiss, of_rule, quality_source, refresh
from test_insight_rules import insight_ledger as insight_ledger
from test_planning_inputs import make_plan, occurrence_data, plan_data, put_occurrence
from test_planning_inputs import planning_ledger as planning_ledger
from test_privacy_lifecycle import action_for, claim, finish, request_job
from test_privacy_lifecycle import lifecycle_http as lifecycle_http
from test_privacy_lifecycle import lifecycle_worker as lifecycle_worker
from test_recurring_series import recurring_ledger as recurring_ledger
from test_staff_analysis import (
    ALL_FIELDS,
    BASE,
    END,
    START,
    TRANSACTION_FIELDS,
    authorize_customer,
    read,
)
from test_staff_analysis import staff_http as staff_http
from test_transfer_matching import account, manual_type, selection, write

pytestmark = pytest.mark.integration


async def completion(ledger, workspace):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        current = await invalidation.snapshot_owner(context, (workspace.id,))
        return await invalidation.complete_owner(
            context, (workspace.id,), "a" * 64, current.revision, "b" * 64, uuid4()
        )


def private_rows(engine, ledger, sql, parameters):
    """Guarded observer for this disposable synthetic tenant; never runtime authority."""
    with engine.begin() as database:
        database.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(database, ledger)
        return database.execute(text(sql), {"tenant": ledger[3].tenant_id, **parameters}).all()


async def test_withdrawal_after_later_source_growth_preserves_recorded_scope_and_owner_facts(
    ledger, staff_http, migration_engine
):
    fixture = staff_http
    assert fixture.ledger is ledger
    bank = await imported(ledger)
    owner_headers, agreement, accepted, _, _ = await authorize_customer(
        fixture, fixture.owner_a, ledger[3], later_sources=True
    )
    administrator = await fixture.login(fixture.administrator)
    assert (await read(fixture, administrator, object_id=str(bank.id))).status_code == 200
    recorded_accounts = accepted["account_ids"]
    assert len(recorded_accounts) == 2
    # Real eligible accounts arrive after the bounded agreement, without changing
    # its customer-confirmed inventory. Withdrawal must never enumerate that growth.
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        for index in range(99):
            await finance.create_account(
                context,
                scope,
                ledger[3].id,
                ledger[7].id,
                AccountInput(f"privacy-growth-{index}", "Synthetic later account", "USD", 2),
            )
        consents_before = await privacy.list_consents(context)
    assert private_rows(
        migration_engine,
        ledger,
        "SELECT count(*) FROM app.accounts WHERE tenant_id=:tenant AND source_workspace_id=:workspace",
        {"workspace": ledger[3].id},
    ) == [(101,)]
    snapshot_sql = (
        "SELECT to_jsonb(t),to_jsonb(v) FROM app.transactions t JOIN app.transaction_versions v "
        "ON (v.tenant_id,v.transaction_id)=(t.tenant_id,t.id) WHERE t.tenant_id=:tenant "
        "AND t.id=:id ORDER BY v.revision"
    )
    before = private_rows(migration_engine, ledger, snapshot_sql, {"id": bank.id})
    withdrawal = {
        **agreement,
        "action": "withdraw",
        "expected_revision": accepted["revision"],
        "request_id": str(uuid4()),
    }
    for headers, changes, expected_status in (
        (administrator, {}, 404),
        (owner_headers, {"expected_revision": 0}, 409),
        (owner_headers, {"document_digest": "0" * 64}, 422),
        (owner_headers, {"fields": ["date"]}, 422),
        (owner_headers, {"later_sources": False}, 422),
    ):
        refused = await fixture.client.post(
            BASE + "/agreement",
            headers=headers,
            json={**withdrawal, **changes, "request_id": str(uuid4())},
        )
        assert refused.status_code == expected_status
    withdrawn = await fixture.client.post(
        BASE + "/agreement", headers=owner_headers, json=withdrawal
    )
    assert withdrawn.status_code == 200
    result = withdrawn.json()
    assert result["state"] == "withdrawn" and result["revision"] == accepted["revision"] + 1
    assert result["account_ids"] == recorded_accounts
    assert result["workspace_ids"] == accepted["workspace_ids"]
    assert result["fields"] == accepted["fields"] and result["later_sources"] is True
    repeated = await fixture.client.post(
        BASE + "/agreement", headers=owner_headers, json=withdrawal
    )
    assert repeated.status_code == 200 and repeated.json() == result
    # A new idempotency key can repeat an already recorded withdrawal without
    # demanding a fresh acceptance or expanding the original inventory.
    again = await fixture.client.post(
        BASE + "/agreement",
        headers=owner_headers,
        json={**withdrawal, "expected_revision": result["revision"], "request_id": str(uuid4())},
    )
    assert again.status_code == 200 and again.json()["state"] == "withdrawn"
    assert again.json()["account_ids"] == recorded_accounts
    denied = await read(fixture, administrator, object_id=str(bank.id))
    assert denied.status_code == 404 and "amount_minor" not in denied.text
    # Human-review withdrawal does not revoke acquisition consent or erase facts.
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert await privacy.list_consents(context) == consents_before
        owner = await finance.get_transaction(
            context, await resolve_scope(context, "workspace", [ledger[3].id]), bank.id
        )
    assert owner.id == bank.id
    assert private_rows(migration_engine, ledger, snapshot_sql, {"id": bank.id}) == before


async def test_mixed_export_walks_all_staff_job_and_completion_pages_without_scope_expansion(
    ledger,
    staff_http,
    analytics_service,
    lifecycle_http,
    lifecycle_worker,
    lifecycle_control,
    migration_engine,
):
    """Staff rows sort after job/completion rows in the merged section9 keyset."""
    fixture = staff_http
    assert fixture.ledger is ledger
    transaction = await imported(ledger)
    await authorize_customer(fixture, fixture.owner_a, ledger[3])
    staff_headers = await fixture.login(fixture.administrator)
    # Actual authorized reads generate more than one export page of audit rows.
    for _ in range(27):
        result = await read(fixture, staff_headers, object_id=str(transaction.id))
        assert result.status_code == 200
    expected_audit = {
        str(row.id)
        for row in private_rows(
            migration_engine,
            ledger,
            "SELECT id FROM app.staff_analysis_audit WHERE tenant_id=:tenant "
            "AND customer_id=:customer AND :workspace=ANY(workspace_ids)",
            {"customer": ledger[1].id, "workspace": ledger[3].id},
        )
    }
    assert len(expected_audit) >= 29
    enrollment = await enroll(ledger, analytics_service)
    job, claimed = await attempt(analytics_service, enrollment)
    current_completion = await completion(ledger, ledger[3])
    other_account = await account(ledger, "privacy-export-retained", workspace=ledger[4])
    unrelated = await enroll(
        ledger,
        analytics_service,
        chosen=query(ledger).model_copy(
            update={
                "view": "business",
                "workspace_ids": (ledger[4].id,),
                "account_ids": (other_account.id,),
            }
        ),
    )
    other_completion = await completion(ledger, ledger[4])
    # Another customer's actual audit is present in the same tenant, outside scope.
    _, foreign = await add_source(ledger, ledger[2], ledger[6], "privacy-export-foreign", -777)
    await authorize_customer(fixture, fixture.owner_b, ledger[6])
    assert (await read(fixture, staff_headers, object_id=str(foreign.id))).status_code == 200

    headers, exported, _ = await request_job(lifecycle_http, ledger)
    assert (
        await finish(lifecycle_worker, lifecycle_control, await claim(ledger, exported["id"]))
        == "ready"
    )
    client, *_ = lifecycle_http
    response = await client.get(f"/api/v1/privacy/jobs/{exported['id']}/download", headers=headers)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    rows = [json.loads(line) for line in response.text.splitlines()]
    audits = [row for row in rows if row.get("record_type") == "staff_access_audit"]
    assert len(audits) == len(expected_audit)
    assert {row["id"] for row in audits} == expected_audit
    assert all(row["customer_id"] == str(ledger[1].id) for row in audits)
    assert all(
        set(row)
        == {
            "id",
            "actor_id",
            "customer_id",
            "action",
            "outcome",
            "revision",
            "recorded_at",
            "record_type",
        }
        for row in audits
    )
    grants = [row for row in rows if row.get("record_type") == "analytics_job_enrollment"]
    attempts = [row for row in rows if row.get("record_type") == "analytics_job_attempt"]
    completed = [row for row in rows if row.get("record_type") == "analytics_rebuild_completion"]
    assert len(grants) == len(attempts) == len(completed) == 1
    assert grants[0]["grant_id"] == str(enrollment.grant_id)
    assert attempts[0]["job_id"] == str(job.job_id)
    assert completed[0]["request_id"] == str(current_completion.request_id)
    assert set(grants[0]) == {
        "record_type",
        "grant_id",
        "workspace_id",
        "status",
        "created_at",
        "revoked_at",
    }
    assert set(attempts[0]) == {
        "record_type",
        "job_id",
        "grant_id",
        "workspace_id",
        "status",
        "evaluated_at",
        "completed_at",
    }
    assert set(completed[0]) == {"record_type", "request_id", "workspace_id", "completed_at"}
    for hidden in (
        analytics_service.principal_id,
        claimed.claim_id,
        unrelated.grant_id,
        other_completion.request_id,
        foreign.id,
        ledger[2].id,
        enrollment.rights_revision,
        job.expected_generation,
    ):
        assert str(hidden) not in response.text
    assert not any(
        {"authority", "account_ids", "workspace_ids", "claim_id", "rights_revision"} & set(row)
        for row in audits + grants + attempts + completed
    )
    # Same-tenant membership supplies no access to another principal's artifact.
    foreign_headers = await lifecycle_http[1](ledger[2])
    assert (
        await client.get(f"/api/v1/privacy/jobs/{exported['id']}/download", headers=foreign_headers)
    ).status_code == 404


async def test_scoped_erase_drains_mixed_derivatives_and_jobs_preserves_other_scope_and_preferences(
    insight_ledger,
    planning_ledger,
    staff_http,
    analytics_service,
    lifecycle_http,
    lifecycle_worker,
    lifecycle_control,
    migration_engine,
):
    ledger = insight_ledger
    assert planning_ledger is staff_http.ledger is ledger
    fixture = staff_http
    personal_choice, personal_insight = await quality_source(ledger)
    personal_insight = await dismiss(ledger, personal_choice, personal_insight)
    personal_choice, personal_plan, _ = await make_plan(ledger)
    personal_occurrence, _ = await put_occurrence(ledger, personal_choice, personal_plan)
    retained_account = await account(ledger, "privacy-retained-bank", workspace=ledger[4])
    retained_bank = await write(
        ledger, "privacy-retained-bank-fact", -4321, target=retained_account
    )
    await manual_type(ledger, retained_bank, "expense")
    retained_choice = await selection(ledger, workspaces=(ledger[4],), accounts=(retained_account,))
    retained_insight = of_rule(await refresh(ledger, retained_choice), "data_quality_issue")
    retained_choice, retained_plan, _ = await make_plan(
        ledger,
        choice=retained_choice,
        data=plan_data(ledger, accounts=(retained_account,), workspace=ledger[4]),
    )
    retained_occurrence, _ = await put_occurrence(
        ledger,
        retained_choice,
        retained_plan,
        data=occurrence_data(ledger, account_id=retained_account.id),
    )
    owner_preference = await preference(
        ledger[0], ledger[1], PresentationChange(choice="CLASSIC", expected_revision=0)
    )
    foreign_preference = await preference(
        ledger[0], ledger[2], PresentationChange(choice="CLASSIC", expected_revision=0)
    )
    owner_headers, agreement, accepted, rights, permitted = await authorize_customer(
        fixture, fixture.owner_a, ledger[3]
    )
    both = [str(ledger[3].id), str(ledger[4].id)]
    accepted = await fixture.client.post(
        BASE + "/agreement",
        headers=owner_headers,
        json={
            **agreement,
            "workspace_ids": both,
            "fields": ALL_FIELDS,
            "expected_revision": accepted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert accepted.status_code == 200
    permitted = await fixture.client.post(
        BASE + "/source-rights",
        headers=owner_headers,
        json={
            **rights,
            "workspace_ids": both,
            "expected_revision": permitted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert permitted.status_code == 200
    administrator = await fixture.login(fixture.administrator)
    delegated = await fixture.client.post(
        BASE + "/delegations",
        headers=administrator,
        json={
            "recipient_id": str(fixture.specialist.id),
            "customer_id": str(ledger[1].id),
            "profile": "transaction_analyst",
            "account_ids": [str(ledger[8].id), str(retained_account.id)],
            "fields": TRANSACTION_FIELDS,
            "start": START,
            "end_exclusive": END,
            "active": True,
            "expected_revision": 0,
            "request_id": str(uuid4()),
        },
    )
    assert delegated.status_code == 200
    personal_banks = private_rows(
        migration_engine,
        ledger,
        "SELECT id FROM app.transactions WHERE tenant_id=:tenant AND account_id=:account",
        {"account": ledger[8].id},
    )
    assert len(personal_banks) == 1
    personal_bank_id = personal_banks[0].id
    for identity in (personal_bank_id, retained_bank.id):
        assert (await read(fixture, administrator, object_id=str(identity))).status_code == 200
    authority_sql = (
        "SELECT g.authority AS agreement,r.authority AS rights "
        "FROM app.staff_analysis_agreements g JOIN app.staff_analysis_source_rights r "
        "ON (r.tenant_id,r.customer_id)=(g.tenant_id,g.customer_id) "
        "WHERE g.tenant_id=:tenant AND g.customer_id=:customer"
    )
    captured_roots = private_rows(
        migration_engine, ledger, authority_sql, {"customer": ledger[1].id}
    )
    assert len(captured_roots) == 1
    original_agreement, original_rights = captured_roots[0]
    removed_connection_key = f"connection:{ledger[7].id}"
    retained_connection_key = f"connection:{retained_account.connection_id}"
    retained_account_key = f"account:{retained_account.id}"
    namespace_key = f"namespace:{ledger[0].kw['info']['namespace_id']}"
    assert removed_connection_key in original_agreement
    assert original_agreement[f"account:{ledger[8].id}"][0] == str(ledger[7].id)
    assert original_agreement[f"account:{ledger[9].id}"][0] == str(ledger[7].id)
    assert original_agreement[retained_account_key][0] == str(retained_account.connection_id)
    assert original_rights[namespace_key] == original_agreement[retained_connection_key][1]
    enrollment = await enroll(ledger, analytics_service)
    retained_enrollment = await enroll(
        ledger,
        analytics_service,
        chosen=query(ledger).model_copy(
            update={
                "view": "business",
                "workspace_ids": (ledger[4].id,),
                "account_ids": (retained_account.id,),
            }
        ),
    )
    retained_job, _ = await attempt(analytics_service, retained_enrollment)
    job, claimed = await attempt(analytics_service, enrollment)
    async with authority.analytics_job_transaction(
        analytics_service.factory,
        analytics_service.principal_id,
        enrollment.grant_id,
        job.job_id,
        claimed.claim_id,
    ) as live_job:
        live_job.require_analytics_scope(live_job.scope)
    before = private_rows(
        migration_engine,
        ledger,
        "SELECT to_jsonb(t),to_jsonb(v) FROM app.transactions t JOIN app.transaction_versions v "
        "ON (v.tenant_id,v.transaction_id)=(t.tenant_id,t.id) WHERE t.tenant_id=:tenant AND t.id=:id ORDER BY v.revision",
        {"id": retained_bank.id},
    )
    assert before
    _, erased, action = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
    privacy_hint = await claim(ledger, erased["id"])
    assert await finish(lifecycle_worker, lifecycle_control, privacy_hint) == "waiting_backup"
    # Retrying the accepted action and delivery does not recreate jobs or effects.
    client, *_ = lifecycle_http
    retry_headers = await lifecycle_http[1]()
    repeated = await client.post("/api/v1/privacy/jobs", headers=retry_headers, json=action)
    assert repeated.status_code == 202 and repeated.json()["id"] == erased["id"]
    assert await finish(lifecycle_worker, lifecycle_control, privacy_hint) in {
        "duplicate",
        "waiting_backup",
    }
    with pytest.raises(FinancialAccessDenied):
        async with authority.analytics_job_transaction(
            analytics_service.factory,
            analytics_service.principal_id,
            enrollment.grant_id,
            job.job_id,
            claimed.claim_id,
        ):
            pytest.fail("Erased automatic job reopened its former authority")
    for table, column, removed, retained in (
        ("planning_plans", "id", personal_plan.id, retained_plan.id),
        ("planning_occurrences", "id", personal_occurrence.id, retained_occurrence.id),
        ("insights", "id", personal_insight.id, retained_insight.id),
        ("analytics_job_grants", "id", enrollment.grant_id, retained_enrollment.grant_id),
        ("analytics_jobs", "id", job.job_id, retained_job.job_id),
    ):
        actual = private_rows(
            migration_engine,
            ledger,
            f"SELECT {column} FROM app.{table} WHERE tenant_id=:tenant AND {column}=ANY(CAST(:ids AS uuid[]))",
            {"ids": [removed, retained]},
        )
        assert actual == [(retained,)]
    for table in (
        "planning_requests",
        "planning_revisions",
        "planning_occurrences",
        "planning_plans",
    ):
        assert private_rows(
            migration_engine,
            ledger,
            f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant AND workspace_id=:workspace",
            {"workspace": ledger[3].id},
        ) == [(0,)]
    for table in ("insight_requests", "insight_history", "insights"):
        assert private_rows(
            migration_engine,
            ledger,
            f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant AND :workspace=ANY(workspace_ids)",
            {"workspace": ledger[3].id},
        ) == [(0,)]
    current = await fixture.client.get(BASE + "/authority", headers=owner_headers)
    assert current.status_code == 200
    assert current.json()["agreement"]["workspace_ids"] == [str(ledger[4].id)]
    assert current.json()["source_rights"]["workspace_ids"] == [str(ledger[4].id)]
    remaining_roots = private_rows(
        migration_engine, ledger, authority_sql, {"customer": ledger[1].id}
    )
    assert len(remaining_roots) == 1
    remaining_agreement, remaining_rights = remaining_roots[0]
    removed_keys = {
        str(ledger[3].id),
        removed_connection_key,
        f"account:{ledger[8].id}",
        f"account:{ledger[9].id}",
    }
    assert remaining_agreement == {
        key: value for key, value in original_agreement.items() if key not in removed_keys
    }
    assert str(ledger[7].id) not in json.dumps(remaining_agreement)
    assert remaining_rights == {
        key: value for key, value in original_rights.items() if key != str(ledger[3].id)
    }
    for key in (str(ledger[4].id), retained_connection_key, retained_account_key):
        assert remaining_agreement[key] == original_agreement[key]
    assert remaining_rights[namespace_key] == original_rights[namespace_key]
    surviving_read = await read(fixture, administrator, object_id=str(retained_bank.id))
    assert surviving_read.status_code == 200
    assert surviving_read.json()["items"][0]["id"] == str(retained_bank.id)
    erased_read = await read(fixture, administrator, object_id=str(personal_bank_id))
    assert erased_read.status_code == 404 and "amount_minor" not in erased_read.text
    delegation = private_rows(
        migration_engine,
        ledger,
        "SELECT account_ids,active FROM app.staff_analysis_delegations WHERE tenant_id=:tenant AND customer_id=:customer",
        {"customer": ledger[1].id},
    )
    assert delegation == [([retained_account.id], False)]
    assert (await preference(ledger[0], ledger[1])).model_dump() == owner_preference.model_dump()
    assert (await preference(ledger[0], ledger[2])).model_dump() == foreign_preference.model_dump()
    after = private_rows(
        migration_engine,
        ledger,
        "SELECT to_jsonb(t),to_jsonb(v) FROM app.transactions t JOIN app.transaction_versions v "
        "ON (v.tenant_id,v.transaction_id)=(t.tenant_id,t.id) WHERE t.tenant_id=:tenant AND t.id=:id ORDER BY v.revision",
        {"id": retained_bank.id},
    )
    assert after == before
    receipt = (
        await client.get(f"/api/v1/privacy/jobs/{erased['id']}", headers=retry_headers)
    ).json()
    assert {stage["name"]: stage["state"] for stage in receipt["stages"]} == {
        "processing": "confirmed",
        "local": "confirmed",
        "external": "not_applicable",
        "backup": "manual_action",
    }
