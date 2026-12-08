"""Public BFF contracts on restricted PostgreSQL, actual sessions and consent."""

from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance
from fincopilot_api.workspace_authorization import resolve_scope
from sqlalchemy import text
from test_finance import facts, imported
from test_finance import ledger as ledger
from test_privacy import clear_financial_consent
from test_privacy import privacy_http as privacy_http

pytestmark = pytest.mark.integration
BASE = "/api/v1/financial"


@pytest.fixture
async def history_http(privacy_http, ledger, migration_engine):
    tx = await imported(ledger, amount=-9007199254740993)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    try:
        yield client, headers, tx
    finally:
        with migration_engine.begin() as db:
            for table in ("purpose_reviews", "attribution_source_versions", "category_decisions"):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )


def query(**values):
    return {"mode": "unified", **values}


async def test_history_reads_and_literal_server_filters_are_local(
    history_http, ledger, monkeypatch
):
    client, headers, tx = history_http

    async def forbidden(*args, **kwargs):
        raise AssertionError("Local history must never acquire provider data")

    from fincopilot_api.providers.quiltt import QuilttClient

    # No runtime provider is enabled by this fixture. Also reject its generic
    # request seam if a future read accidentally introduces network acquisition.
    monkeypatch.setattr(QuilttClient, "_request", forbidden)
    result = await client.get(BASE + "/transactions", headers=headers, params=query())
    assert result.status_code == 200, result.text
    page = result.json()
    assert page["provider_calls"] == 0 and page["coverage"] == "bounded_local_window"
    assert page["items"][0]["transaction"]["amount"]["amount_minor"] == "-9007199254740993"
    assert page["items"][0]["transaction"]["id"] == str(tx.id)
    empty = await client.get(
        BASE + "/transactions", headers=headers, params=query(search="not the merchant")
    )
    assert empty.status_code == 200 and empty.json()["items"] == []
    assert empty.json()["scanned"] == 1
    invalid = await client.get(
        BASE + "/transactions", headers=headers, params=query(start="2026-12-07", end="2026-11-01")
    )
    assert invalid.status_code == 422


async def test_filtered_empty_windows_still_have_stable_continuation(history_http, ledger):
    client, headers, tx = history_http
    for index in range(3):
        await imported(ledger, "window-" + str(index))
    cursor = None
    seen = []
    for _ in range(4):
        params = query(limit=1, search="absent", **({"cursor": cursor} if cursor else {}))
        result = await client.get(BASE + "/transactions", headers=headers, params=params)
        assert result.status_code == 200, result.text
        page = result.json()
        assert page["items"] == [] and page["scanned"] == 1
        if page["next_cursor"] is None:
            break
        assert page["next_cursor"] not in seen
        seen.append(page["next_cursor"])
        cursor = page["next_cursor"]
    assert len(seen) == 3 and page["next_cursor"] is None


async def test_many_equal_date_records_page_once_in_stable_uuid_order(history_http, ledger):
    client, headers, tx = history_http
    expected = {str(tx.id)}
    for index in range(31):
        expected.add(str((await imported(ledger, "bounded-" + str(index))).id))
    seen = []
    cursor = None
    for _ in range(3):
        result = await client.get(
            BASE + "/transactions",
            headers=headers,
            params=query(limit=15, **({"cursor": cursor} if cursor else {})),
        )
        assert result.status_code == 200, result.text
        value = result.json()
        assert value["scanned"] <= 15
        seen.extend(row["transaction"]["id"] for row in value["items"])
        cursor = value["next_cursor"]
        if cursor is None:
            break
    assert cursor is None and len(seen) == 32
    assert seen == sorted(expected)


async def test_public_detail_and_bank_revision_history_preserve_original_money(
    history_http, ledger
):
    client, headers, tx = history_http
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.import_transaction(
            context,
            scope,
            ledger[8].id,
            "transaction",
            facts(amount=-9007199254740992, merchant="Corrected synthetic merchant"),
            1,
        )
    response = await client.get(
        BASE + f"/transactions/{tx.id}/history", headers=headers, params=query(limit=1)
    )
    assert response.status_code == 200, response.text
    assert response.json()["has_more"]
    assert response.json()["items"][0]["source_revision"] == 2
    older = await client.get(
        BASE + f"/transactions/{tx.id}/history", headers=headers, params=query(limit=1, offset=1)
    )
    assert older.json()["items"][0]["source_revision"] == 1
    assert older.json()["items"][0]["amount"]["amount_minor"] == "-9007199254740993"


async def test_category_confirmation_replay_conflict_and_bank_fact_protection(history_http):
    client, headers, tx = history_http
    path = BASE + f"/transactions/{tx.id}/category"
    body = {
        "source_revision": 1,
        "classification_revision": 0,
        "category_revision": 0,
        "category_code": "expenses.equipment",
        "request_id": str(uuid4()),
    }
    first = await client.post(path, headers=headers, params=query(), json=body)
    assert first.status_code == 200, first.text
    assert first.json()["category"]["confirmed"]
    replay = await client.post(path, headers=headers, params=query(), json=body)
    assert replay.status_code == 200 and replay.json()["category_revision"] == 1
    conflict = await client.post(
        path,
        headers=headers,
        params=query(),
        json={**body, "request_id": str(uuid4()), "category_code": "expenses.software"},
    )
    assert conflict.status_code == 409
    protected = await client.post(
        path, headers=headers, params=query(), json={**body, "amount_minor": "0"}
    )
    assert protected.status_code == 422
    assert first.json()["transaction"]["amount"]["amount_minor"] == "-9007199254740993"


async def test_purpose_with_invalid_allocation_rolls_back_and_valid_review_is_atomic(
    history_http, ledger
):
    client, headers, tx = history_http
    current = (
        await client.get(BASE + f"/transactions/{tx.id}", headers=headers, params=query())
    ).json()
    body = {
        "input_token": current["purpose"]["input_token"],
        "review_revision": 0,
        "purpose": "personal",
        "request_id": str(uuid4()),
        "entries": [
            {
                "workspace_id": str(ledger[3].id),
                "purpose": "personal",
                "amount": {"amount_minor": "-1", "currency": "USD", "currency_exponent": 2},
            }
        ],
    }
    path = BASE + f"/transactions/{tx.id}/purpose"
    invalid = await client.post(path, headers=headers, params=query(), json=body)
    assert invalid.status_code == 422, invalid.text
    unchanged = (
        await client.get(BASE + f"/transactions/{tx.id}", headers=headers, params=query())
    ).json()
    assert (
        unchanged["purpose"]["review_revision"] == 0
        and unchanged["transaction"]["allocation_revision"] == 0
    )
    body["entries"][0]["amount"]["amount_minor"] = "-9007199254740993"
    success = await client.post(path, headers=headers, params=query(), json=body)
    assert success.status_code == 200, success.text
    assert (
        success.json()["purpose"]["confirmed"]
        and success.json()["transaction"]["allocation_revision"] == 1
    )
    stale = await client.post(
        path, headers=headers, params=query(), json={**body, "request_id": str(uuid4())}
    )
    assert stale.status_code == 409


async def test_source_subset_foreign_object_and_missing_csrf_are_denied(
    history_http, ledger, privacy_http
):
    client, headers, tx = history_http
    for path in (f"/transactions/{tx.id}", f"/transactions/{tx.id}/history"):
        denied = await client.get(
            BASE + path,
            headers=headers,
            params={"mode": "workspace", "workspace_id": str(ledger[4].id)},
        )
        assert denied.status_code == 404
    bad = await client.get(
        BASE + "/transactions", headers=headers, params=query(account_id=str(uuid4()))
    )
    assert bad.status_code == 404
    mutation = await client.post(
        BASE + f"/transactions/{tx.id}/purpose",
        headers={k: v for k, v in headers.items() if k != "X-CSRF-Token"},
        params=query(),
        json={
            "input_token": "a" * 64,
            "review_revision": 0,
            "purpose": "personal",
            "request_id": str(uuid4()),
        },
    )
    assert mutation.status_code == 403
    stranger_headers = await privacy_http[1](privacy_http[3])
    for path in (f"/transactions/{tx.id}", f"/transactions/{tx.id}/history"):
        assert (
            await client.get(BASE + path, headers=stranger_headers, params=query())
        ).status_code == 404
    assert (
        await client.get(BASE + "/transactions", headers=stranger_headers, params=query())
    ).json()["items"] == []


async def test_revoked_consent_and_stale_session_cannot_reuse_history_or_write(
    history_http, ledger
):
    client, headers, tx = history_http
    assert (
        await client.get(
            BASE + f"/transactions/{tx.id}",
            headers={**headers, "X-Session-Generation": "0" * 64},
            params=query(),
        )
    ).status_code == 409
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    assert (
        await client.get(BASE + f"/transactions/{tx.id}", headers=headers, params=query())
    ).status_code == 404
    result = await client.get(BASE + "/transactions", headers=headers, params=query())
    assert result.status_code == 200 and result.json()["items"] == []


async def test_quality_requires_explicit_policy_and_reports_unknown_coverage(history_http):
    client, headers, _ = history_http
    assert (
        await client.get(
            BASE + "/data-quality",
            headers=headers,
            params=query(start="2026-11-01", end="2026-12-07"),
        )
    ).status_code == 422
    result = await client.get(
        BASE + "/data-quality",
        headers=headers,
        params=query(
            start="2026-11-01",
            end="2026-12-07",
            balance_max_age_hours=24,
            transaction_max_age_hours=48,
        ),
    )
    assert result.status_code == 200, result.text
    value = result.json()
    assert value["status"] in ("unknown", "not_ready", "ready_with_warnings")
    assert all(
        group["policy_version"] == "explicit-browser-evaluation-v1" for group in value["groups"]
    )
