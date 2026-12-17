"""ADR-027 staff reads with actual synthetic customers, BFF sessions and PostgreSQL."""

import time
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from financial_fixture import tenant_transaction
from fincopilot_api import privacy, staff_authority
from fincopilot_api.app import create_app
from fincopilot_api.database import session_scope
from fincopilot_api.identity import principal_for_identity
from fincopilot_api.settings import load_settings
from fincopilot_financial_domain.errors import FinancialAccessDenied
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_races import run_fenced_read
from test_analytics_scope import add_source
from test_balance_analytics import record as record_balance
from test_finance import imported
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_privacy import clear_financial_consent

pytestmark = pytest.mark.integration
BASE = "/api/v1/staff-analysis"
ACCOUNT_FIELDS = [
    "label",
    "account_type",
    "currency",
    "currency_exponent",
    "current",
    "available",
    "observed_at",
]
TRANSACTION_FIELDS = ["date", "amount_minor", "currency", "currency_exponent", "status", "merchant"]
ALL_FIELDS = sorted(set(ACCOUNT_FIELDS + TRANSACTION_FIELDS))
START, END = "2026-11-01", "2026-12-01"


@pytest.fixture
async def staff_http(ledger, migration_engine):
    """Two independent customer identities and separate administrator/specialist."""
    factory, owner_a, owner_b, personal, *_ = ledger
    settings = load_settings()
    extras = []
    for _ in range(2):
        async with session_scope(factory) as session:
            extras.append(
                await principal_for_identity(
                    session,
                    settings.oidc_issuer,
                    "p215-staff-" + uuid4().hex,
                    None,
                )
            )
    administrator, specialist = extras
    tenant = personal.tenant_id
    with migration_engine.begin() as db:
        for user, role in ((administrator, "tenant_admin"), (specialist, "tenant_user")):
            db.execute(
                text(
                    "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES (:tenant,:user,:role)"
                ),
                {"tenant": tenant, "user": user.id, "role": role},
            )
    identities = (owner_a, owner_b, administrator, specialist)
    with migration_engine.connect() as db:
        subjects = dict(
            db.execute(
                text("SELECT id,oidc_subject FROM app.users WHERE id=ANY(CAST(:ids AS uuid[]))"),
                {"ids": [user.id for user in identities]},
            ).all()
        )
    app = create_app(settings)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    tokens = {
        user.id: jwt.encode(
            {
                "iss": settings.oidc_issuer,
                "sub": subjects[user.id],
                "aud": "fincopilot-api",
                "azp": "fincopilot-bff",
                "typ": "Bearer",
                "jti": uuid4().hex,
                "iat": now,
                "exp": now + 300,
            },
            key,
            algorithm="RS256",
            headers={"kid": "staff-test"},
        )
        for user in identities
    }
    try:
        async with app.router.lifespan_context(app):
            app.state.oidc.keys = {
                "staff-test": jwt.PyJWK.from_json(
                    jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())
                )
            }
            app.state.oidc.expires = time.monotonic() + 300
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url=settings.app_origin,
            ) as client:

                async def login(user):
                    cookie, _ = await app.state.sessions_store.create(
                        tokens[user.id], await app.state.oidc.access(tokens[user.id])
                    )
                    cookie_header = {"Cookie": "fc_session=" + cookie}
                    initial = (await client.get("/api/auth/session", headers=cookie_header)).json()
                    selected = await client.post(
                        "/api/auth/tenant",
                        headers={
                            **cookie_header,
                            "Origin": settings.app_origin,
                            "X-CSRF-Token": initial["csrf_token"],
                        },
                        json={
                            "tenant_id": str(tenant),
                            "session_generation": initial["session_generation"],
                        },
                    )
                    assert selected.status_code == 200, selected.text
                    current = selected.json()
                    return {
                        **cookie_header,
                        "Origin": settings.app_origin,
                        "X-CSRF-Token": current["csrf_token"],
                        "X-Tenant-Id": str(tenant),
                        "X-Session-Generation": current["session_generation"],
                    }

                yield SimpleNamespace(
                    client=client,
                    login=login,
                    app=app,
                    owner_a=owner_a,
                    owner_b=owner_b,
                    administrator=administrator,
                    specialist=specialist,
                    ledger=ledger,
                    migration_engine=migration_engine,
                    tenant=tenant,
                )
    finally:
        # This nonce-owned tenant is disposable. The kernel's exact table names
        # are filled below once its migration contract is integrated.
        with migration_engine.begin() as db:
            for table in (
                "staff_analysis_requests",
                "staff_analysis_audit",
                "staff_analysis_delegations",
                "staff_analysis_source_rights",
                "staff_analysis_agreements",
            ):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant}
                )
            db.execute(
                text(
                    "DELETE FROM app.tenant_memberships WHERE tenant_id=:tenant AND user_id=ANY(CAST(:ids AS uuid[]))"
                ),
                {"tenant": tenant, "ids": [user.id for user in extras]},
            )
            db.execute(
                text("DELETE FROM app.users WHERE id=ANY(CAST(:ids AS uuid[]))"),
                {"ids": [user.id for user in extras]},
            )


async def authorize_customer(
    fixture, customer, workspace, *, fields=ALL_FIELDS, later_sources=False
):
    headers = await fixture.login(customer)
    document = await fixture.client.get(BASE + "/document", headers=headers)
    assert document.status_code == 200, document.text
    value = document.json()
    agreement = {
        "workspace_ids": [str(workspace.id)],
        "expected_revision": 0,
        "action": "accept",
        "document_id": value["document_id"],
        "document_version": value["document_version"],
        "document_digest": value["document_digest"],
        "start": START,
        "end_exclusive": END,
        "fields": fields,
        "later_sources": later_sources,
        "request_id": str(uuid4()),
    }
    accepted = await fixture.client.post(BASE + "/agreement", headers=headers, json=agreement)
    assert accepted.status_code == 200, accepted.text
    rights = {
        "workspace_ids": [str(workspace.id)],
        "expected_revision": 0,
        "active": True,
        "start": START,
        "end_exclusive": END,
        "request_id": str(uuid4()),
    }
    permitted = await fixture.client.post(BASE + "/source-rights", headers=headers, json=rights)
    assert permitted.status_code == 200, permitted.text
    return headers, agreement, accepted.json(), rights, permitted.json()


def read_query(kind="transactions", **changes):
    return {
        "kind": kind,
        "start": START,
        "end_exclusive": END,
        "fields": TRANSACTION_FIELDS if kind == "transactions" else ACCOUNT_FIELDS,
        **changes,
    }


async def read(fixture, headers, kind="transactions", **changes):
    return await fixture.client.post(
        BASE + "/" + kind + "/query",
        headers=headers,
        json=read_query(kind, **changes),
    )


async def test_administrator_reads_two_eligible_customers_without_self_grants(staff_http):
    fixture = staff_http
    ledger = fixture.ledger
    first = await imported(ledger, amount=-9007199254740993)
    await record_balance(
        ledger,
        ledger[8],
        "p215-staff-known",
        9007199254741000,
        9007199254740993,
        at=datetime(2026, 11, 25, 12, tzinfo=timezone.utc),
    )
    second_account, second = await add_source(ledger, ledger[2], ledger[6], "staff-second", -3000)
    await authorize_customer(fixture, fixture.owner_a, ledger[3])
    await authorize_customer(fixture, fixture.owner_b, ledger[6])
    headers = await fixture.login(fixture.administrator)
    transactions = await read(fixture, headers)
    assert transactions.status_code == 200, transactions.text
    result = transactions.json()
    assert {item["id"] for item in result["items"]} == {str(first.id), str(second.id)}
    assert result["total_count"] == 2
    accounts = await read(fixture, headers, "accounts")
    assert accounts.status_code == 200, accounts.text
    assert {item["id"] for item in accounts.json()["items"]} == {
        str(ledger[8].id),
        str(ledger[9].id),
        str(second_account.id),
    }
    actual = next(item for item in accounts.json()["items"] if item["id"] == str(ledger[8].id))
    assert actual["available"] == {
        "amount_minor": "9007199254740993",
        "currency": "USD",
        "currency_exponent": 2,
    }
    assert actual["observed_at"].startswith("2026-11-25T12:00:00")
    await record_balance(
        ledger,
        ledger[8],
        "p215-staff-newer-unknown",
        None,
        None,
        at=datetime(2026, 11, 26, 12, tzinfo=timezone.utc),
    )
    unknown = await read(fixture, headers, "accounts", account_id=str(ledger[8].id))
    assert unknown.status_code == 200, unknown.text
    assert unknown.json()["items"][0]["available"] is None
    assert unknown.json()["items"][0]["current"] is None
    assert unknown.json()["items"][0]["observed_at"].startswith("2026-11-26T12:00:00")
    assert "9007199254740993" in transactions.text
    for forbidden in ("external_id", "provider_token", "source_facts", "full_number", "allocation"):
        assert forbidden not in transactions.text + accounts.text


async def test_legacy_customer_has_owner_access_but_no_implicit_staff_acceptance(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    admin_headers = await fixture.login(fixture.administrator)
    response = await read(fixture, admin_headers, customer_id=str(fixture.owner_a.id))
    assert response.status_code == 404
    assert str(transaction.id) not in response.text
    owner_headers = await fixture.login(fixture.owner_a)
    owner = await fixture.client.get(
        "/api/v1/transactions/" + str(transaction.id),
        headers=owner_headers,
        params={"mode": "unified"},
    )
    assert owner.status_code == 200, owner.text


async def test_customer_agreement_is_explicit_versioned_and_admin_cannot_accept_for_owner(
    staff_http,
):
    fixture = staff_http
    await imported(fixture.ledger)
    owner_headers, agreement, accepted, _, _ = await authorize_customer(
        fixture, fixture.owner_a, fixture.ledger[3]
    )
    assert accepted["revision"] == 1
    current = await fixture.client.get(BASE + "/authority", headers=owner_headers)
    assert current.status_code == 200, current.text
    assert current.json()["agreement"] == accepted
    assert current.json()["source_rights"]["revision"] == 1
    assert "authority" not in current.json()["agreement"]
    replay = await fixture.client.post(BASE + "/agreement", headers=owner_headers, json=agreement)
    assert replay.status_code == 200 and replay.json()["revision"] == 1
    stale_version = await fixture.client.post(
        BASE + "/agreement",
        headers=owner_headers,
        json={
            **agreement,
            "expected_revision": 1,
            "document_version": agreement["document_version"] + 1,
            "request_id": str(uuid4()),
        },
    )
    assert stale_version.status_code == 422
    administrator_headers = await fixture.login(fixture.administrator)
    own = await fixture.client.get(BASE + "/authority", headers=administrator_headers)
    assert own.status_code == 200 and own.json() == {"agreement": None, "source_rights": None}
    forbidden = await fixture.client.post(
        BASE + "/agreement",
        headers=administrator_headers,
        json={
            **agreement,
            "request_id": str(uuid4()),
        },
    )
    assert forbidden.status_code == 404


async def test_withdrawn_customer_agreement_immediately_denies_saved_detail(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    owner_headers, agreement, accepted, _, _ = await authorize_customer(
        fixture, fixture.owner_a, fixture.ledger[3]
    )
    staff_headers = await fixture.login(fixture.administrator)
    before = await read(fixture, staff_headers, object_id=str(transaction.id))
    assert before.status_code == 200, before.text
    withdrawal = await fixture.client.post(
        BASE + "/agreement",
        headers=owner_headers,
        json={
            **agreement,
            "action": "withdraw",
            "expected_revision": accepted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert withdrawal.status_code == 200, withdrawal.text
    for filters in (
        {"object_id": str(transaction.id)},
        {"customer_id": str(fixture.owner_a.id)},
        {"customer_id": str(fixture.owner_a.id), "search": "Synthetic"},
    ):
        denied = await read(fixture, staff_headers, **filters)
        assert denied.status_code == 404
        assert str(transaction.id) not in denied.text and "amount_minor" not in denied.text


async def test_source_human_review_right_is_separate_and_revocable(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    owner_headers, _, _, rights, permitted = await authorize_customer(
        fixture, fixture.owner_a, fixture.ledger[3]
    )
    staff_headers = await fixture.login(fixture.administrator)
    assert (await read(fixture, staff_headers, object_id=str(transaction.id))).status_code == 200
    revoked = await fixture.client.post(
        BASE + "/source-rights",
        headers=owner_headers,
        json={
            **rights,
            "active": False,
            "expected_revision": permitted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert revoked.status_code == 200, revoked.text
    assert (await read(fixture, staff_headers, object_id=str(transaction.id))).status_code == 404
    owner = await fixture.client.get(
        "/api/v1/transactions/" + str(transaction.id),
        headers=owner_headers,
        params={"mode": "unified"},
    )
    assert owner.status_code == 200, owner.text


async def test_covered_later_linked_mock_source_appears_for_administrator(staff_http):
    fixture = staff_http
    ledger = fixture.ledger
    await imported(ledger)
    await authorize_customer(fixture, fixture.owner_a, ledger[3], later_sources=True)
    headers = await fixture.login(fixture.administrator)
    initial = await read(fixture, headers)
    assert initial.status_code == 200 and initial.json()["total_count"] == 1
    account, transaction = await add_source(
        ledger, fixture.owner_a, ledger[3], "staff-covered-later", -2345
    )
    current = await read(fixture, headers, object_id=str(transaction.id))
    assert current.status_code == 200, current.text
    assert current.json()["items"][0]["account_id"] == str(account.id)
    assert current.json()["items"][0]["amount_minor"] == "-2345"


async def test_uncovered_later_source_is_denied_until_customer_updates_agreement(staff_http):
    fixture = staff_http
    ledger = fixture.ledger
    await imported(ledger)
    owner_headers, agreement, accepted, _, _ = await authorize_customer(
        fixture, fixture.owner_a, ledger[3], later_sources=False
    )
    _, transaction = await add_source(
        ledger, fixture.owner_a, ledger[3], "staff-later-uncovered", -1000
    )
    staff_headers = await fixture.login(fixture.administrator)
    denied = await read(fixture, staff_headers, object_id=str(transaction.id))
    assert denied.status_code == 404
    updated = await fixture.client.post(
        BASE + "/agreement",
        headers=owner_headers,
        json={
            **agreement,
            "expected_revision": accepted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert updated.status_code == 200, updated.text
    allowed = await read(fixture, staff_headers, object_id=str(transaction.id))
    assert allowed.status_code == 200, allowed.text


async def delegate(
    fixture,
    *,
    profile="transaction_analyst",
    fields=TRANSACTION_FIELDS,
    revision=0,
    active=True,
    **changes,
):
    headers = await fixture.login(fixture.administrator)
    body = {
        "recipient_id": str(fixture.specialist.id),
        "customer_id": str(fixture.owner_a.id),
        "expected_revision": revision,
        "profile": profile,
        "account_ids": [str(fixture.ledger[8].id)],
        "fields": fields,
        "start": START,
        "end_exclusive": END,
        "active": active,
        "request_id": str(uuid4()),
        **changes,
    }
    return body, await fixture.client.post(BASE + "/delegations", headers=headers, json=body)


async def test_transaction_delegation_is_limited_by_customer_account_fields_and_period(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    await authorize_customer(fixture, fixture.owner_a, fixture.ledger[3])
    staff_headers = await fixture.login(fixture.specialist)
    assert (await read(fixture, staff_headers)).status_code == 404
    fields = ["date", "merchant"]
    _, grant = await delegate(
        fixture, fields=fields, start="2026-11-20", end_exclusive="2026-11-30"
    )
    assert grant.status_code == 200, grant.text
    response = await read(
        fixture, staff_headers, fields=fields, start="2026-11-20", end_exclusive="2026-11-30"
    )
    assert response.status_code == 200, response.text
    assert response.json()["total_count"] == 1
    assert response.json()["items"][0]["id"] == str(transaction.id)
    assert set(response.json()["items"][0]) == {
        "id",
        "customer_id",
        "workspace_id",
        "account_id",
        "date",
        "merchant",
    }
    assert (await read(fixture, staff_headers, fields=fields)).status_code == 404
    assert (
        await read(fixture, staff_headers, start="2026-11-20", end_exclusive="2026-11-30")
    ).status_code == 404
    assert (
        await read(
            fixture,
            staff_headers,
            fields=fields,
            start="2026-11-20",
            end_exclusive="2026-11-30",
            customer_id=str(fixture.owner_b.id),
        )
    ).status_code == 404
    assert (
        await read(
            fixture,
            staff_headers,
            fields=fields,
            start="2026-11-20",
            end_exclusive="2026-11-30",
            account_id=str(fixture.ledger[9].id),
        )
    ).status_code == 404
    assert (await read(fixture, staff_headers, "accounts")).status_code == 404


async def test_account_reviewer_does_not_gain_transaction_or_delegation_writes(staff_http):
    fixture = staff_http
    await imported(fixture.ledger)
    await authorize_customer(fixture, fixture.owner_a, fixture.ledger[3])
    body, grant = await delegate(fixture, profile="account_reviewer", fields=ACCOUNT_FIELDS)
    assert grant.status_code == 200, grant.text
    specialist_headers = await fixture.login(fixture.specialist)
    nav = await fixture.client.get(
        "/api/v1/dashboard-presets/navigation", headers=specialist_headers
    )
    assert nav.status_code == 200
    assert nav.json()["tools"] == [
        {"profile": "account_reviewer", "key": "account_dashboard", "available": True}
    ]
    accounts = await read(fixture, specialist_headers, "accounts")
    assert accounts.status_code == 200, accounts.text
    assert {row["id"] for row in accounts.json()["items"]} == {str(fixture.ledger[8].id)}
    assert (await read(fixture, specialist_headers)).status_code == 404
    escalated = await fixture.client.post(
        BASE + "/delegations",
        headers=specialist_headers,
        json={
            **body,
            "expected_revision": 1,
            "recipient_id": str(fixture.administrator.id),
            "request_id": str(uuid4()),
        },
    )
    assert escalated.status_code == 404


async def test_delegation_cannot_exceed_current_customer_agreement(staff_http):
    fixture = staff_http
    await imported(fixture.ledger)
    await authorize_customer(
        fixture, fixture.owner_a, fixture.ledger[3], fields=["date", "merchant"]
    )
    _, excess = await delegate(fixture, fields=TRANSACTION_FIELDS)
    assert excess.status_code == 404
    _, foreign = await delegate(
        fixture,
        fields=["date"],
        account_ids=[str(fixture.ledger[9].id)],
        customer_id=str(fixture.owner_b.id),
    )
    assert foreign.status_code == 404


async def test_revoked_delegation_and_membership_invalidate_existing_staff_session(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    await authorize_customer(fixture, fixture.owner_a, fixture.ledger[3])
    body, grant = await delegate(fixture)
    assert grant.status_code == 200, grant.text
    specialist_headers = await fixture.login(fixture.specialist)
    assert (
        await read(fixture, specialist_headers, object_id=str(transaction.id))
    ).status_code == 200
    admin_headers = await fixture.login(fixture.administrator)
    revoked = await fixture.client.post(
        BASE + "/delegations",
        headers=admin_headers,
        json={
            **body,
            "active": False,
            "expected_revision": grant.json()["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert revoked.status_code == 200, revoked.text
    assert (
        await read(fixture, specialist_headers, object_id=str(transaction.id))
    ).status_code == 404
    with fixture.migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": fixture.tenant, "user": fixture.administrator.id},
        )
    denied = await read(fixture, admin_headers, object_id=str(transaction.id))
    assert denied.status_code == 404


async def test_staff_query_search_count_pagination_and_minimized_customer_audit(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    await authorize_customer(fixture, fixture.owner_a, fixture.ledger[3])
    staff_headers = await fixture.login(fixture.administrator)
    page = await read(fixture, staff_headers, search="Synthetic", limit=1)
    assert page.status_code == 200, page.text
    assert page.json()["total_count"] == 1 and page.json()["next_offset"] is None
    assert page.json()["items"][0]["id"] == str(transaction.id)
    empty = await read(fixture, staff_headers, search="Absent merchant")
    assert empty.status_code == 200, empty.text
    assert empty.json()["items"] == [] and empty.json()["total_count"] == 0
    owner_headers = await fixture.login(fixture.owner_a)
    audit = await fixture.client.get(BASE + "/audit", headers=owner_headers)
    assert audit.status_code == 200, audit.text
    assert audit.json()["items"]
    for item in audit.json()["items"]:
        assert set(item) == {
            "id",
            "actor_id",
            "customer_id",
            "action",
            "outcome",
            "revision",
            "recorded_at",
        }
    assert str(fixture.administrator.id) in audit.text
    reads = [item for item in audit.json()["items"] if item["action"] == "read.transactions"]
    assert reads and all(item["revision"] == 1 for item in reads)
    for forbidden in (
        "merchant",
        "amount_minor",
        "Synthetic store",
        "provider_token",
        "account_id",
    ):
        assert forbidden not in audit.text


async def test_statistics_only_profile_never_grants_identified_reads_or_drilldown(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    await authorize_customer(fixture, fixture.owner_a, fixture.ledger[3])
    _, grant = await delegate(
        fixture,
        profile="statistics_analyst",
        fields=["amount_minor", "currency", "currency_exponent"],
    )
    assert grant.status_code == 200, grant.text
    headers = await fixture.login(fixture.specialist)
    for filters in (
        {},
        {"object_id": str(transaction.id)},
        {"search": "Synthetic"},
        {"customer_id": str(fixture.owner_a.id)},
        {"limit": 1},
    ):
        denied = await read(fixture, headers, **filters)
        assert denied.status_code == 404
        assert str(transaction.id) not in denied.text and "amount_minor" not in denied.text
    assert (await read(fixture, headers, "accounts")).status_code == 404


@pytest.mark.parametrize("revocation", ["agreement", "source-rights", "delegation"])
async def test_staff_current_read_serializes_authority_revocation_on_actual_database_locks(
    staff_http, revocation
):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    _, agreement, accepted, rights, permitted = await authorize_customer(
        fixture, fixture.owner_a, fixture.ledger[3]
    )
    grant_body, grant = await delegate(fixture)
    assert grant.status_code == 200, grant.text
    customer = fixture.owner_a if revocation != "delegation" else fixture.administrator
    selected = staff_authority.StaffReadQuery.model_validate(
        read_query(object_id=str(transaction.id))
    )

    async def reader(captured, entered, release):
        async with tenant_transaction(fixture.ledger[0], fixture.specialist) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            value = await staff_authority.read(context, selected)
            assert value.items[0].id == transaction.id
            captured["revision"] = value.revision
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(fixture.ledger[0], customer) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            if revocation == "agreement":
                await staff_authority.agreement(
                    context,
                    staff_authority.AgreementDecision.model_validate(
                        {
                            **agreement,
                            "action": "withdraw",
                            "expected_revision": accepted["revision"],
                            "request_id": str(uuid4()),
                        }
                    ),
                )
            elif revocation == "source-rights":
                await staff_authority.source_rights(
                    context,
                    staff_authority.SourceRightsDecision.model_validate(
                        {
                            **rights,
                            "active": False,
                            "expected_revision": permitted["revision"],
                            "request_id": str(uuid4()),
                        }
                    ),
                )
            else:
                await staff_authority.delegate(
                    context,
                    staff_authority.DelegationDecision.model_validate(
                        {
                            **grant_body,
                            "active": False,
                            "expected_revision": grant.json()["revision"],
                            "request_id": str(uuid4()),
                        }
                    ),
                )

    await run_fenced_read(reader, revoker, fixture.migration_engine)
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(fixture.ledger[0], fixture.specialist) as context:
            await staff_authority.read(context, selected)


@pytest.mark.parametrize(
    "signature",
    [
        "app.staff_read(jsonb)",
        "app.staff_agreement(jsonb)",
        "app.staff_source_rights(jsonb)",
        "app.staff_delegate(jsonb)",
        "app.staff_audit(integer,integer)",
    ],
)
async def test_staff_functions_do_not_expose_tables_or_public_execute(
    ledger, migration_engine, signature
):
    with migration_engine.connect() as db:
        row = db.execute(
            text(
                "SELECT p.prosecdef,p.proconfig,r.rolname FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner "
                "WHERE p.oid=CAST(:signature AS regprocedure)"
            ),
            {"signature": signature},
        ).one()
        public = db.scalar(
            text(
                "SELECT EXISTS(SELECT 1 FROM pg_proc p,"
                "LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) a "
                "WHERE p.oid=CAST(:signature AS regprocedure) AND a.grantee=0 AND a.privilege_type='EXECUTE')"
            ),
            {"signature": signature},
        )
    assert row[0] is True and row[2] == "fincopilot_migrator"
    assert {value.replace(" ", "") for value in row[1]} == {"search_path=pg_catalog,pg_temp"}
    assert public is False
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        for table in (
            "staff_analysis_agreements",
            "staff_analysis_source_rights",
            "staff_analysis_delegations",
        ):
            with pytest.raises(DBAPIError) as error:
                async with context.session.begin_nested():
                    await context.session.execute(text(f"SELECT * FROM app.{table}"))
            assert error.value.orig.sqlstate == "42501"


async def test_staff_cross_tenant_objects_and_caller_widened_contract_are_denied(
    staff_http, second_tenant
):
    fixture = staff_http
    await imported(fixture.ledger)
    await authorize_customer(fixture, fixture.owner_a, fixture.ledger[3])
    headers = await fixture.login(fixture.administrator)
    for filters in (
        {"object_id": str(second_tenant[4].id)},
        {"account_id": str(second_tenant[3].id)},
    ):
        denied = await read(fixture, headers, **filters)
        assert denied.status_code == 404
        assert str(second_tenant[4].id) not in denied.text
    mismatched_tenant = await read(
        fixture, {**headers, "X-Tenant-Id": str(second_tenant[1].tenant_id)}
    )
    assert mismatched_tenant.status_code == 404
    for values in (
        {"limit": 26},
        {"limit": True},
        {"offset": 10001},
        {"fields": ["provider_token"]},
        {"purpose": "external_ai"},
        {"end_exclusive": START},
    ):
        invalid = await read(fixture, headers, **values)
        assert invalid.status_code == 422
        assert "provider_token" not in invalid.text and "external_ai" not in invalid.text
    # A denied financial read rolls its original transaction back. Its separate
    # minimized audit transaction must survive without recording the probed IDs.
    audit = await fixture.client.get(BASE + "/audit", headers=headers)
    assert audit.status_code == 200, audit.text
    denied_reads = [
        item
        for item in audit.json()["items"]
        if item["outcome"] == "denied" and item["action"] == "read.transactions"
    ]
    assert denied_reads
    assert all(item["actor_id"] == str(fixture.administrator.id) for item in denied_reads)
    assert all(item["customer_id"] is None for item in denied_reads)
    assert str(second_tenant[4].id) not in audit.text and str(second_tenant[3].id) not in audit.text


async def test_staff_revision_changes_with_authority_even_when_bank_values_stay_equal(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    owner_headers, agreement, accepted, _, _ = await authorize_customer(
        fixture, fixture.owner_a, fixture.ledger[3]
    )
    headers = await fixture.login(fixture.administrator)
    before = await read(fixture, headers, object_id=str(transaction.id))
    assert before.status_code == 200, before.text
    revised = await fixture.client.post(
        BASE + "/agreement",
        headers=owner_headers,
        json={
            **agreement,
            "expected_revision": accepted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert revised.status_code == 200, revised.text
    after = await read(fixture, headers, object_id=str(transaction.id))
    assert after.status_code == 200, after.text
    assert before.json()["items"] == after.json()["items"]
    assert before.json()["revision"] != after.json()["revision"]


async def test_staff_read_does_not_authorize_owner_detail_or_classification_mutation(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    await authorize_customer(fixture, fixture.owner_a, fixture.ledger[3])
    headers = await fixture.login(fixture.administrator)
    assert (await read(fixture, headers, object_id=str(transaction.id))).status_code == 200
    raw = await fixture.client.get(
        "/api/v1/transactions/" + str(transaction.id),
        headers=headers,
        params={"mode": "unified"},
    )
    assert raw.status_code == 404
    write = await fixture.client.post(
        "/api/v1/transactions/" + str(transaction.id) + "/classification",
        headers=headers,
        params={"mode": "unified"},
        json={
            "source_revision": 1,
            "classification_revision": 0,
            "economic_type": "expense",
            "purpose": "business",
        },
    )
    assert write.status_code == 404


async def test_namespace_generation_reactivation_does_not_revive_old_human_review(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    owner_headers, agreement, accepted, rights, permitted = await authorize_customer(
        fixture, fixture.owner_a, fixture.ledger[3]
    )
    headers = await fixture.login(fixture.administrator)
    assert (await read(fixture, headers, object_id=str(transaction.id))).status_code == 200
    namespace = fixture.ledger[0].kw["info"]["namespace_id"]
    with fixture.migration_engine.connect() as db:
        before = db.scalar(
            text("SELECT event_generation FROM app.provider_namespaces WHERE id=:id"),
            {"id": namespace},
        )
    for status in ("revoked", "active"):
        with fixture.migration_engine.begin() as db:
            db.execute(
                text("UPDATE app.provider_namespaces SET status=:status WHERE id=:id"),
                {"id": namespace, "status": status},
            )
        denied = await read(fixture, headers, object_id=str(transaction.id))
        assert denied.status_code == 404
        assert "amount_minor" not in denied.text
    with fixture.migration_engine.connect() as db:
        after = db.scalar(
            text("SELECT event_generation FROM app.provider_namespaces WHERE id=:id"),
            {"id": namespace},
        )
    assert after > before
    renewed_agreement = await fixture.client.post(
        BASE + "/agreement",
        headers=owner_headers,
        json={
            **agreement,
            "expected_revision": accepted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert renewed_agreement.status_code == 200, renewed_agreement.text
    assert (await read(fixture, headers, object_id=str(transaction.id))).status_code == 404
    renewed_rights = await fixture.client.post(
        BASE + "/source-rights",
        headers=owner_headers,
        json={
            **rights,
            "expected_revision": permitted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert renewed_rights.status_code == 200, renewed_rights.text
    allowed = await read(fixture, headers, object_id=str(transaction.id))
    assert allowed.status_code == 200, allowed.text


async def test_recipient_membership_reactivation_requires_fresh_staff_delegation(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    await authorize_customer(fixture, fixture.owner_a, fixture.ledger[3])
    delegation, granted = await delegate(fixture)
    assert granted.status_code == 200, granted.text
    headers = await fixture.login(fixture.specialist)
    assert (await read(fixture, headers, object_id=str(transaction.id))).status_code == 200
    with fixture.migration_engine.connect() as db:
        before = db.scalar(
            text(
                "SELECT version FROM app.tenant_memberships WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": fixture.tenant, "user": fixture.specialist.id},
        )
    for status in ("revoked", "active"):
        with fixture.migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.tenant_memberships SET status=:status WHERE tenant_id=:tenant AND user_id=:user"
                ),
                {"tenant": fixture.tenant, "user": fixture.specialist.id, "status": status},
            )
    # Obtain a genuine current session after reactivation; stale browser generation
    # rejection alone would not prove the persisted delegation cannot revive.
    fresh_headers = await fixture.login(fixture.specialist)
    denied = await read(fixture, fresh_headers, object_id=str(transaction.id))
    assert denied.status_code == 404
    with fixture.migration_engine.connect() as db:
        after = db.scalar(
            text(
                "SELECT version FROM app.tenant_memberships WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": fixture.tenant, "user": fixture.specialist.id},
        )
    assert after > before
    admin_headers = await fixture.login(fixture.administrator)
    renewed = await fixture.client.post(
        BASE + "/delegations",
        headers=admin_headers,
        json={
            **delegation,
            "expected_revision": granted.json()["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert renewed.status_code == 200, renewed.text
    allowed = await read(fixture, fresh_headers, object_id=str(transaction.id))
    assert allowed.status_code == 200, allowed.text


async def test_financial_processing_consent_regrant_does_not_revive_staff_authority(staff_http):
    fixture = staff_http
    transaction = await imported(fixture.ledger)
    owner_headers, agreement, accepted, rights, permitted = await authorize_customer(
        fixture, fixture.owner_a, fixture.ledger[3]
    )
    headers = await fixture.login(fixture.administrator)
    assert (await read(fixture, headers, object_id=str(transaction.id))).status_code == 200
    await clear_financial_consent(fixture.ledger[0], fixture.owner_a, fixture.ledger[3].id)
    assert (await read(fixture, headers, object_id=str(transaction.id))).status_code == 404
    async with tenant_transaction(fixture.ledger[0], fixture.owner_a) as context:
        await privacy.grant(context, fixture.ledger[3].id, "financial_data", privacy.POLICY_VERSION)
    owner = await fixture.client.get(
        "/api/v1/transactions/" + str(transaction.id),
        headers=owner_headers,
        params={"mode": "unified"},
    )
    assert owner.status_code == 200, owner.text
    assert (await read(fixture, headers, object_id=str(transaction.id))).status_code == 404
    renewed_agreement = await fixture.client.post(
        BASE + "/agreement",
        headers=owner_headers,
        json={
            **agreement,
            "expected_revision": accepted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert renewed_agreement.status_code == 200, renewed_agreement.text
    assert (await read(fixture, headers, object_id=str(transaction.id))).status_code == 404
    renewed_rights = await fixture.client.post(
        BASE + "/source-rights",
        headers=owner_headers,
        json={
            **rights,
            "expected_revision": permitted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert renewed_rights.status_code == 200, renewed_rights.text
    assert (await read(fixture, headers, object_id=str(transaction.id))).status_code == 200


async def test_staff_restore_quarantine_is_private_to_migrator(ledger, migration_engine):
    with migration_engine.connect() as db:
        security, configuration, owner = db.execute(
            text(
                "SELECT p.prosecdef,p.proconfig,r.rolname FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner "
                "WHERE p.oid='app.staff_restore_quarantine()'::regprocedure"
            )
        ).one()
        public = db.scalar(
            text(
                "SELECT EXISTS(SELECT 1 FROM pg_proc p,"
                "LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) a "
                "WHERE p.oid='app.staff_restore_quarantine()'::regprocedure "
                "AND a.grantee=0 AND a.privilege_type='EXECUTE')"
            )
        )
    assert security is True and owner == "fincopilot_migrator" and public is False
    assert {value.replace(" ", "") for value in configuration} == {"search_path=pg_catalog,pg_temp"}
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        with pytest.raises(DBAPIError) as error:
            async with context.session.begin_nested():
                await context.session.execute(text("SELECT app.staff_restore_quarantine()"))
        assert error.value.orig.sqlstate == "42501"


async def test_personal_navigation_tracks_current_delegation_only(staff_http):
    fixture = staff_http
    await imported(fixture.ledger)
    await authorize_customer(fixture, fixture.owner_a, fixture.ledger[3])
    headers = await fixture.login(fixture.specialist)

    async def tools():
        response = await fixture.client.get("/api/v1/dashboard-presets/navigation", headers=headers)
        assert response.status_code == 200
        assert str(fixture.owner_a.id) not in response.text
        assert str(fixture.ledger[8].id) not in response.text
        return response.json()["tools"]

    assert await tools() == []
    _, grant = await delegate(fixture)
    assert grant.status_code == 200
    assert await tools() == [
        {"profile": "transaction_analyst", "key": "transaction_dashboard", "available": True}
    ]
    _, revoked = await delegate(fixture, revision=grant.json()["revision"], active=False)
    assert revoked.status_code == 200
    assert await tools() == []
