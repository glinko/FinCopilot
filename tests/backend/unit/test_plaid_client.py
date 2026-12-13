"""Mock-transport contracts, never a hosted Sandbox or persistence verdict."""

import asyncio
import json
import logging
import socket
from datetime import date
from decimal import Decimal
from uuid import uuid4

import httpx2 as httpx
import pytest
from fincopilot_api.providers import plaid as p
from fincopilot_api.providers.contracts import ErrorCode
from pydantic import SecretStr, ValidationError

ACCESS = "access-sandbox-private-fixture"
PUBLIC = "public-sandbox-private-fixture"
LINK = "link-sandbox-private-fixture"
CURSOR = "private-fixture-cursor"


def config(**changes):
    return p.PlaidConfig(
        **{
            "reference": "fixture",
            "client_id": SecretStr("private-fixture-client"),
            "secret": SecretStr("private-fixture-secret"),
            "enabled": True,
            **changes,
        }
    )


def credential(**changes):
    return p.ItemCredential(
        **{
            "configuration_ref": "fixture",
            "item_id": "private-fixture-item",
            "access_token": SecretStr(ACCESS),
            **changes,
        }
    )


def transaction(**changes):
    return {
        "transaction_id": "private-fixture-transaction",
        "account_id": "private-fixture-account",
        "amount": 10,
        "iso_currency_code": "USD",
        "date": "2026-12-01",
        "pending": False,
        "pending_transaction_id": None,
        "name": "Synthetic shop",
        **changes,
    }


def page(**changes):
    return {
        "added": [transaction()],
        "modified": [],
        "removed": [],
        "has_more": False,
        "next_cursor": CURSOR,
        "transactions_update_status": "HISTORICAL_UPDATE_COMPLETE",
        **changes,
    }


def item(**changes):
    return {"item_id": "private-fixture-item", "institution_id": "ins_synthetic", **changes}


def accounts(**changes):
    return {
        "item": item(),
        "accounts": [
            {
                "account_id": "private-fixture-account",
                "type": "depository",
                "subtype": "checking",
                "balances": {
                    "current": 10,
                    "available": None,
                    "limit": None,
                    "iso_currency_code": "USD",
                },
            }
        ],
        **changes,
    }


def client_for(body, status=200):
    return p.PlaidClient(
        config(), httpx.MockTransport(lambda req: httpx.Response(status, json=body))
    )


def no_private_output(value):
    text = str(value)
    leaked = any(
        secret in text
        for secret in (
            ACCESS,
            PUBLIC,
            LINK,
            CURSOR,
            "private-fixture-client",
            "private-fixture-secret",
            "private-fixture-item",
            "private-fixture-transaction",
            "private-fixture-account",
        )
    )
    assert not leaked, "Private transport data leaked through minimized output"


@pytest.mark.parametrize(
    "changes",
    [
        {"environment": "production"},
        {"api_version": "future"},
        {"enabled": 1},
        {"base_url": "https://other.invalid"},
        {"secret": SecretStr("secret\ninvalid")},
    ],
)
def test_config_refuses_production_unpinned_or_unsafe_configuration(changes):
    with pytest.raises(ValidationError) as error:
        config(**changes)
    no_private_output(error.value)


async def test_default_off_is_enforced_before_any_transport_operation():
    calls = []

    def forbidden(request):
        calls.append(True)
        raise AssertionError("Disabled transport reached network")

    configured = config().model_dump(exclude={"enabled"})
    client = p.PlaidClient(p.PlaidConfig(**configured), httpx.MockTransport(forbidden))
    with pytest.raises(p.PlaidFailure) as error:
        await client.accounts(credential())
    assert error.value.reason == "disabled" and calls == []
    await client.aclose()


async def test_exact_decimal_cached_null_balances_and_no_unnecessary_fields_or_logs(
    caplog, monkeypatch
):
    def forbidden(*args, **kwargs):
        raise AssertionError("Mock client attempted socket access")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    wire = accounts()
    wire["accounts"][0].update(
        mask="private-mask", name="private-name", official_name="private-legal-name"
    )
    raw = json.dumps(wire).replace('"current": 10', '"current": 9007199254740993.01')
    seen = []

    def response(request):
        seen.append(request)
        return httpx.Response(200, content=raw)

    client = p.PlaidClient(config(), httpx.MockTransport(response))
    with caplog.at_level(logging.DEBUG):
        result = await client.accounts(credential())
    assert result.accounts[0].balances.current == Decimal("9007199254740993.01")
    assert result.accounts[0].balances.available is None
    assert result.accounts[0].balances.last_updated_datetime is None
    assert "mask" not in result.accounts[0].model_dump()
    assert seen[0].url == "https://sandbox.plaid.com/accounts/get"
    assert seen[0].headers["Plaid-Version"] == p.VERSION
    assert set(json.loads(seen[0].content)) == {"client_id", "secret", "access_token"}
    no_private_output(repr(client) + repr(config()) + repr(result) + caplog.text)
    await client.aclose()


@pytest.mark.parametrize(
    "amount", [True, "1.23", 1.23, None, Decimal("NaN"), Decimal("Infinity"), Decimal("1e1000")]
)
def test_transaction_requires_bounded_exact_numbers(amount):
    with pytest.raises(ValidationError):
        p.Transaction.model_validate(transaction(amount=amount))


def test_raw_bank_dto_preserves_sign_pending_currency_and_actual_times_only():
    row = p.Transaction.model_validate(
        transaction(
            amount=Decimal("-0.10"),
            pending=True,
            pending_transaction_id="pending-fixture",
            authorized_date="2026-11-30",
            datetime="2026-12-01T08:30:00Z",
            authorized_datetime="2026-11-30T08:30:00Z",
            personal_finance_category={"primary": "IGNORED"},
            merchant_name="not-selected",
            location={"address": "not-selected"},
        )
    )
    assert row.amount == Decimal(
        "-0.10"
    )  # Plaid credit remains negative until common normalization.
    assert row.pending is True and row.pending_transaction_id == "pending-fixture"
    assert (
        row.authorized_date == date(2026, 11, 30) and row.datetime.utcoffset().total_seconds() == 0
    )
    assert (
        "personal_finance_category" not in row.model_dump()
        and "merchant_name" not in row.model_dump()
    )
    unknown = p.Transaction.model_validate(
        transaction(iso_currency_code=None, unofficial_currency_code="BTC")
    )
    assert unknown.iso_currency_code is None and unknown.unofficial_currency_code == "BTC"
    no_private_output(row)


@pytest.mark.parametrize(
    "changes",
    [
        {"date": "2026-12-01T00:00:00Z"},
        {"pending": 1},
        {"iso_currency_code": "USD", "unofficial_currency_code": "BTC"},
        {"datetime": "2026-12-01T08:30:00"},
        {"authorized_date": 1},
    ],
)
def test_raw_bank_dto_rejects_ambiguous_dates_flags_and_currency(changes):
    with pytest.raises(ValidationError):
        p.Transaction.model_validate(transaction(**changes))


@pytest.mark.parametrize(
    "path,payload",
    [
        ("https://production.plaid.com/accounts/get", {}),
        ("/accounts/get?secret=x", {}),
        ("/accounts/balance/get", {}),
        ("/transactions/refresh", {}),
        ("/accounts/get", {"access_token": ACCESS, "secret": "override"}),
        ("/accounts/get", {"access_token": "access-production-private"}),
        ("/transactions/sync", {"access_token": ACCESS, "count": 100, "account_id": "foreign"}),
        ("/transactions/sync", {"access_token": ACCESS, "count": 100, "cursor": "now"}),
    ],
)
async def test_fixed_allowlist_refuses_endpoint_credential_product_or_subset_expansion(
    path, payload
):
    calls = []
    client = p.PlaidClient(config(), httpx.MockTransport(lambda req: calls.append(True)))
    with pytest.raises(p.PlaidFailure):
        await client._post(path, payload)
    assert calls == []


async def test_link_create_and_update_use_only_transactions_no_unapproved_products():
    payloads = []

    def response(request):
        payloads.append(json.loads(request.content))
        return httpx.Response(200, json={"link_token": LINK, "expiration": "2026-12-14T12:00:00Z"})

    client = p.PlaidClient(config(), httpx.MockTransport(response))
    link = await client.create_link_token(uuid4())
    await client.create_link_token(uuid4(), access_token=SecretStr(ACCESS))
    assert payloads[0]["products"] == ["transactions"]
    assert "products" not in payloads[1] and payloads[1]["access_token"] == ACCESS
    assert all(set(row["user"]) == {"client_user_id"} for row in payloads)
    assert all(
        not ({"webhook", "redirect_uri", "auth", "identity", "hosted_link"} & row.keys())
        for row in payloads
    )
    no_private_output(link)


async def test_exchange_private_credential_and_modern_link_result_are_exact_and_minimized():
    def response(request):
        if request.url.path == "/item/public_token/exchange":
            return httpx.Response(
                200, json={"item_id": "private-fixture-item", "access_token": ACCESS}
            )
        return httpx.Response(
            200,
            json={
                "link_token": LINK,
                "link_sessions": [
                    {
                        "link_session_id": "session-fixture",
                        "finished_at": "2026-12-13T12:00:00Z",
                        "results": {
                            "item_add_results": [
                                {
                                    "public_token": PUBLIC,
                                    "accounts": [
                                        {"id": "private-fixture-account", "mask": "not-selected"}
                                    ],
                                    "institution": {
                                        "institution_id": "ins_synthetic",
                                        "name": "not-selected",
                                    },
                                }
                            ]
                        },
                        "events": [{"private": "not-selected"}],
                    }
                ],
            },
        )

    client = p.PlaidClient(config(), httpx.MockTransport(response))
    token = await client.exchange_public_token(SecretStr(PUBLIC))
    snapshot = await client.get_link_token(SecretStr(LINK))
    assert token.configuration_ref == "fixture" and token.access_token.get_secret_value() == ACCESS
    assert snapshot.sessions[0].public_tokens[0].get_secret_value() == PUBLIC
    assert snapshot.sessions[0].account_ids == ("private-fixture-account",)
    assert not hasattr(snapshot.sessions[0], "events")
    no_private_output(repr(token) + repr(snapshot))


@pytest.mark.parametrize(
    "body",
    [
        {"link_token": "link-sandbox-foreign", "link_sessions": []},
        {
            "link_token": LINK,
            "link_sessions": [
                {
                    "link_session_id": "fixture",
                    "results": {
                        "item_add_results": [{"public_token": PUBLIC}, {"public_token": PUBLIC}]
                    },
                }
            ],
        },
        {
            "link_token": LINK,
            "link_sessions": [
                {
                    "link_session_id": "fixture",
                    "results": {"item_add_results": [{"public_token": PUBLIC}]},
                    "on_success": {"public_token": PUBLIC + "-foreign"},
                }
            ],
        },
    ],
)
async def test_link_inventory_substitution_or_multiple_item_ambiguity_is_refused(body):
    with pytest.raises(p.PlaidFailure):
        await client_for(body).get_link_token(SecretStr(LINK))


@pytest.mark.parametrize("kind", ["sessions", "accounts"])
async def test_duplicate_link_session_or_account_identity_is_rejected(kind):
    row = {
        "link_session_id": "session-fixture",
        "finished_at": None,
        "results": {
            "item_add_results": [
                {
                    "public_token": PUBLIC,
                    "accounts": [
                        {"id": "private-fixture-account"},
                        {"id": "private-fixture-account"},
                    ],
                }
            ]
        },
    }
    if kind == "sessions":
        row["results"] = {"item_add_results": []}
    body = {"link_token": LINK, "link_sessions": [row, row] if kind == "sessions" else [row]}
    with pytest.raises(p.PlaidFailure) as error:
        await client_for(body).get_link_token(SecretStr(LINK))
    assert error.value.code == ErrorCode.INVALID_RESPONSE
    no_private_output(error.value)


async def test_documented_legacy_link_success_is_distinct_from_modern_results():
    snapshot = await client_for(
        {
            "link_token": LINK,
            "link_sessions": [
                {
                    "link_session_id": "session-fixture",
                    "finished_at": None,
                    "on_success": {
                        "public_token": PUBLIC,
                        "metadata": {
                            "institution": {"institution_id": "ins_synthetic"},
                            "accounts": [{"id": "private-fixture-account"}],
                        },
                    },
                }
            ],
        }
    ).get_link_token(SecretStr(LINK))
    assert snapshot.sessions[0].public_tokens[0].get_secret_value() == PUBLIC
    assert snapshot.sessions[0].institution_id == "ins_synthetic"


@pytest.mark.parametrize("conflict", [None, "accounts", "institution"])
async def test_matching_redundant_link_results_are_accepted_and_conflicting_scopes_refused(
    conflict,
):
    modern = {
        "public_token": PUBLIC,
        "accounts": [{"id": "private-fixture-account"}],
        "institution": {"institution_id": "ins_synthetic"},
    }
    prior = {
        "accounts": [
            {"id": "foreign-account" if conflict == "accounts" else "private-fixture-account"}
        ],
        "institution": {
            "institution_id": "ins_foreign" if conflict == "institution" else "ins_synthetic"
        },
    }
    client = client_for(
        {
            "link_token": LINK,
            "link_sessions": [
                {
                    "link_session_id": "session-fixture",
                    "finished_at": None,
                    "results": {"item_add_results": [modern]},
                    "on_success": {"public_token": PUBLIC, "metadata": prior},
                }
            ],
        }
    )
    if conflict is None:
        result = await client.get_link_token(SecretStr(LINK))
        assert len(result.sessions) == 1 and len(result.sessions[0].public_tokens) == 1
    else:
        with pytest.raises(p.PlaidFailure) as error:
            await client.get_link_token(SecretStr(LINK))
        no_private_output(error.value)


@pytest.mark.parametrize(
    "body", [{}, {"access_token": "access-production-private", "item_id": "foreign"}]
)
async def test_malformed_exchange_preserves_uncertain_mutation_without_echo_or_retry(body):
    calls = []
    client = p.PlaidClient(
        config(),
        httpx.MockTransport(lambda req: (calls.append(True), httpx.Response(200, json=body))[1]),
    )
    with pytest.raises(p.PlaidFailure) as error:
        await client.exchange_public_token(SecretStr(PUBLIC))
    assert error.value.outcome_unknown is True and len(calls) == 1
    no_private_output(error.value)


@pytest.mark.parametrize(
    "provider_code,reason,error_code",
    [
        ("ITEM_NOT_FOUND", "item_not_found", ErrorCode.DISCONNECTED),
        ("SANDBOX_ITEM_EXPIRED", "item_expired", ErrorCode.DISCONNECTED),
        ("ITEM_LOGIN_REQUIRED", "denied", ErrorCode.DENIED),
        ("INVALID_API_KEYS", "denied", ErrorCode.DENIED),
        ("PRODUCT_NOT_READY", "not_ready", ErrorCode.UNAVAILABLE),
        ("TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION", "mutation", ErrorCode.UNAVAILABLE),
        ("INSTITUTION_DOWN", "unavailable", ErrorCode.UNAVAILABLE),
    ],
)
async def test_closed_errors_preserve_operational_distinctions_without_messages(
    provider_code, reason, error_code
):
    client = client_for(
        {"error_code": provider_code, "error_message": ACCESS, "request_id": PUBLIC}, 400
    )
    with pytest.raises(p.PlaidFailure) as error:
        await client.accounts(credential())
    assert error.value.reason == reason and error.value.code == error_code
    no_private_output(error.value)


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308, 429, 500])
async def test_redirect_rate_limit_and_server_errors_never_follow_or_blindly_retry(status):
    calls = []

    def response(request):
        calls.append(request.url)
        return httpx.Response(
            status, headers={"Location": "https://other.invalid/private"}, json={}
        )

    client = p.PlaidClient(config(), httpx.MockTransport(response))
    with pytest.raises(p.PlaidFailure):
        await client.accounts(credential())
    assert len(calls) == 1 and calls[0].host == "sandbox.plaid.com"


@pytest.mark.parametrize(
    "body", [b'{"has_more":true,"has_more":false}', b'{"amount":NaN}', b"[]", b"private-non-json"]
)
async def test_malformed_duplicate_or_nonfinite_wire_response_is_sanitized(body):
    client = p.PlaidClient(
        config(), httpx.MockTransport(lambda req: httpx.Response(200, content=body))
    )
    with pytest.raises(p.PlaidFailure) as error:
        await client.accounts(credential())
    assert error.value.code == ErrorCode.INVALID_RESPONSE
    no_private_output(error.value)


async def test_oversize_stream_is_closed_and_does_not_expose_body():
    class Stream(httpx.AsyncByteStream):
        closed = False

        async def __aiter__(self):
            yield b"x" * p.MAX_BYTES
            yield b"private-extra-byte"

        async def aclose(self):
            self.closed = True

    stream = Stream()
    client = p.PlaidClient(
        config(), httpx.MockTransport(lambda req: httpx.Response(200, stream=stream))
    )
    with pytest.raises(p.PlaidFailure) as error:
        await client.accounts(credential())
    assert stream.closed and error.value.code == ErrorCode.INVALID_RESPONSE


async def test_foreign_configuration_or_item_inventory_cannot_pass_as_owned():
    calls = []
    client = p.PlaidClient(
        config(),
        httpx.MockTransport(
            lambda req: (
                calls.append(True),
                httpx.Response(200, json=accounts(item=item(item_id="foreign-item"))),
            )[1]
        ),
    )
    with pytest.raises(p.PlaidFailure) as error:
        await client.accounts(credential(configuration_ref="foreign"))
    assert calls == [] and error.value.code == ErrorCode.DENIED
    with pytest.raises(p.PlaidFailure) as error:
        await client.accounts(credential())
    assert len(calls) == 1 and error.value.code == ErrorCode.DENIED


async def test_terminal_update_stages_all_deltas_and_keeps_empty_updates_valid():
    calls = []

    def response(request):
        calls.append(json.loads(request.content))
        if len(calls) == 1:
            return httpx.Response(200, json=page(has_more=True, next_cursor="page-one"))
        return httpx.Response(
            200,
            json=page(
                added=[],
                modified=[transaction(transaction_id="modified-fixture", amount=-5)],
                removed=[
                    {"transaction_id": "removed-fixture", "account_id": "private-fixture-account"}
                ],
            ),
        )

    staged = await p.PlaidClient(config(), httpx.MockTransport(response)).stage_update(
        credential(), SecretStr("initial-fixture")
    )
    assert len(staged.added) == len(staged.modified) == len(staged.removed) == 1
    assert staged.pages == 2 and staged.restarts == 0
    assert staged.next_cursor.get_secret_value() == CURSOR
    assert [row["cursor"] for row in calls] == ["initial-fixture", "page-one"]
    no_private_output(staged)
    empty = await client_for(page(added=[], transactions_update_status="NOT_READY")).stage_update(
        credential()
    )
    assert empty.added == empty.modified == empty.removed == ()
    assert empty.transactions_update_status == "NOT_READY"  # Not evidence of historical coverage.
    assert empty.checkpoint_available is False


async def test_initial_empty_not_ready_cursor_is_an_explicit_noncheckpoint_without_polling():
    calls = []

    def response(request):
        calls.append(json.loads(request.content))
        return httpx.Response(
            200, json=page(added=[], next_cursor="", transactions_update_status="NOT_READY")
        )

    result = await p.PlaidClient(config(), httpx.MockTransport(response)).stage_update(credential())
    assert result.added == result.modified == result.removed == ()
    assert result.transactions_update_status == "NOT_READY" and result.checkpoint_available is False
    assert result.initial_cursor is None and result.next_cursor.get_secret_value() == ""
    assert result.pages == 1 and len(calls) == 1 and "cursor" not in calls[0]
    no_private_output(result)


@pytest.mark.parametrize(
    "change",
    [
        {"added": [transaction()]},
        {"modified": [transaction()]},
        {
            "removed": [
                {"transaction_id": "removed-fixture", "account_id": "private-fixture-account"}
            ]
        },
        {"has_more": True},
        {"transactions_update_status": "INITIAL_UPDATE_COMPLETE"},
        {"transactions_update_status": "HISTORICAL_UPDATE_COMPLETE"},
        {"transactions_update_status": "TRANSACTIONS_UPDATE_STATUS_UNKNOWN"},
        {"transactions_update_status": None},
    ],
)
async def test_empty_provider_cursor_never_accepts_rows_more_pages_or_nonpending_status(change):
    body = page(added=[], next_cursor="", transactions_update_status="NOT_READY")
    body.update(change)
    if change.get("transactions_update_status", "present") is None:
        del body["transactions_update_status"]
    with pytest.raises(p.PlaidFailure) as error:
        await client_for(body).transactions_page(credential())
    assert error.value.code == ErrorCode.INVALID_RESPONSE


async def test_existing_checkpoint_cannot_be_reset_to_empty_by_a_not_ready_response():
    body = page(added=[], next_cursor="", transactions_update_status="NOT_READY")
    with pytest.raises(p.PlaidFailure) as error:
        await client_for(body).stage_update(credential(), SecretStr("existing-checkpoint"))
    assert error.value.code == ErrorCode.INVALID_RESPONSE and not hasattr(
        error.value, "next_cursor"
    )


@pytest.mark.parametrize("cursor", ["", "now"])
async def test_empty_or_migration_only_initial_cursor_cannot_start_provider_work(cursor):
    calls = []
    client = p.PlaidClient(config(), httpx.MockTransport(lambda req: calls.append(True)))
    with pytest.raises(p.PlaidFailure) as error:
        await client.stage_update(credential(), SecretStr(cursor))
    assert error.value.code == ErrorCode.INVALID_REQUEST and calls == []


async def test_not_ready_empty_cursor_after_a_partial_page_cannot_discard_staged_facts():
    calls = []

    def response(request):
        calls.append(True)
        body = (
            page(has_more=True, next_cursor="page-one")
            if len(calls) == 1
            else page(added=[], next_cursor="", transactions_update_status="NOT_READY")
        )
        return httpx.Response(200, json=body)

    with pytest.raises(p.PlaidFailure) as error:
        await p.PlaidClient(config(), httpx.MockTransport(response)).stage_update(credential())
    assert len(calls) == 2 and error.value.code == ErrorCode.INVALID_RESPONSE
    assert not hasattr(error.value, "added") and not hasattr(error.value, "next_cursor")


async def test_valid_empty_ready_update_keeps_usable_cursor_without_claiming_history_interval():
    result = await client_for(page(added=[])).stage_update(credential())
    assert result.checkpoint_available is True and result.next_cursor.get_secret_value() == CURSOR
    assert result.added == result.modified == result.removed == ()
    assert not hasattr(result, "coverage_start") and not hasattr(result, "coverage_end")


async def test_mutation_restarts_entire_update_from_original_cursor_and_discards_old_pages():
    calls = []

    def response(request):
        calls.append(json.loads(request.content).get("cursor"))
        if len(calls) == 1:
            return httpx.Response(
                200,
                json=page(
                    has_more=True,
                    next_cursor="page-one",
                    added=[transaction(transaction_id="discard-me")],
                ),
            )
        if len(calls) == 2:
            return httpx.Response(
                400, json={"error_code": "TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION"}
            )
        return httpx.Response(200, json=page(added=[transaction(transaction_id="keep-me")]))

    result = await p.PlaidClient(config(), httpx.MockTransport(response)).stage_update(
        credential(), SecretStr("initial-fixture")
    )
    assert calls == ["initial-fixture", "page-one", "initial-fixture"]
    assert [row.transaction_id for row in result.added] == ["keep-me"] and result.restarts == 1


@pytest.mark.parametrize(
    "kind", ["same_page", "same_page_modified", "same_page_removed", "next_added", "next_modified"]
)
async def test_repeated_or_conflicting_transaction_identity_cannot_form_a_complete_update(kind):
    calls = []

    def response(request):
        calls.append(True)
        body = page()
        if kind == "same_page":
            body["added"] = [transaction(), transaction()]
        elif kind == "same_page_modified":
            body["modified"] = [transaction(amount=-50)]
        elif kind == "same_page_removed":
            body["removed"] = [
                {
                    "transaction_id": transaction()["transaction_id"],
                    "account_id": transaction()["account_id"],
                }
            ]
        elif len(calls) == 1:
            body.update(has_more=True, next_cursor="page-one")
        elif kind == "next_modified":
            body.update(added=[], modified=[transaction(amount=-50)])
        return httpx.Response(200, json=body)

    with pytest.raises(p.PlaidFailure) as error:
        await p.PlaidClient(config(), httpx.MockTransport(response)).stage_update(credential())
    assert error.value.code == ErrorCode.INVALID_RESPONSE
    assert not hasattr(error.value, "next_cursor")
    no_private_output(error.value)


@pytest.mark.parametrize(
    "options",
    [{"max_pages": 21}, {"max_pages": True}, {"max_restarts": 3}, {"max_restarts": False}],
)
async def test_staging_budgets_are_strictly_bounded_before_provider_work(options):
    calls = []
    with pytest.raises(p.PlaidFailure):
        await p.PlaidClient(
            config(), httpx.MockTransport(lambda req: calls.append(True))
        ).stage_update(credential(), **options)
    assert calls == []


def test_default_transport_disables_environment_proxies_and_automatic_retries(monkeypatch):
    calls = []
    monkeypatch.setattr(p.httpx, "AsyncHTTPTransport", lambda **kwargs: calls.append(kwargs))
    p.PlaidClient(config())
    assert calls == [{"trust_env": False, "retries": 0}]


@pytest.mark.parametrize("failure", ["read", "page_limit", "cycle", "mutation_budget"])
async def test_incomplete_or_failed_update_never_returns_partial_rows_or_cursor(failure):
    calls = []

    def response(request):
        calls.append(True)
        if failure == "read" and len(calls) == 2:
            raise httpx.ReadTimeout(ACCESS)
        if failure == "mutation_budget":
            return httpx.Response(
                400, json={"error_code": "TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION"}
            )
        return httpx.Response(200, json=page(has_more=True, next_cursor="same-page"))

    client = p.PlaidClient(config(), httpx.MockTransport(response))
    with pytest.raises(p.PlaidFailure) as error:
        await client.stage_update(credential(), max_pages=1 if failure == "page_limit" else 20)
    assert len(calls) <= 3
    assert not hasattr(error.value, "next_cursor") and not hasattr(error.value, "added")
    no_private_output(error.value)


@pytest.mark.parametrize(
    "body", [{}, {"request_id": ""}, {"request_id": 1}, {"request_id": "x" * 129}]
)
async def test_removal_requires_valid_private_acknowledgement(body):
    with pytest.raises(p.PlaidFailure) as error:
        await client_for(body).remove_item(credential())
    assert error.value.outcome_unknown is True


async def test_valid_removal_receipt_is_discarded_and_transport_failure_is_uncertain():
    assert (
        await client_for({"request_id": "private-provider-request"}).remove_item(credential())
        is None
    )
    calls = []

    def failed(request):
        calls.append(True)
        raise httpx.ReadTimeout(ACCESS)

    with pytest.raises(p.PlaidFailure) as error:
        await p.PlaidClient(config(), httpx.MockTransport(failed)).remove_item(credential())
    assert error.value.outcome_unknown is True and len(calls) == 1
    no_private_output(error.value)


async def test_cancelled_stage_propagates_without_returning_a_partial_batch():
    started = asyncio.Event()

    async def pending(request):
        started.set()
        await asyncio.Event().wait()

    task = asyncio.create_task(
        p.PlaidClient(config(), httpx.MockTransport(pending)).stage_update(credential())
    )
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
