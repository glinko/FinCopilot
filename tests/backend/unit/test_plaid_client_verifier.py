"""Disposable client verifier always attempts owned cleanup; no live network."""

import importlib.util
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.plaid import ItemCredential, PlaidFailure, Transaction
from pydantic import SecretStr

SPEC = importlib.util.spec_from_file_location(
    "plaid_client_verifier",
    Path(__file__).resolve().parents[3] / "scripts/verify-plaid-sandbox-client.py",
)
V = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(V)


class Creator:
    def __init__(self, fail_create=False):
        self.calls = []
        self.fail_create = fail_create

    def post(self, path, payload):
        self.calls.append(path)
        if path == "/sandbox/public_token/create":
            if self.fail_create:
                raise ValueError("synthetic-private-provider-message")
            return {"public_token": "public-sandbox-synthetic-private"}
        return {}


class Client:
    def __init__(self, *, fail_read=False, fail_remove=False, post_remove="item_not_found"):
        self.credential = ItemCredential(
            configuration_ref="p225_probe",
            item_id="synthetic-private-item",
            access_token=SecretStr("access-sandbox-synthetic-private"),
        )
        self.fail_read, self.fail_remove = fail_read, fail_remove
        self.post_remove = post_remove
        self.closed = self.removed = False
        self.remove_attempts = 0

    async def exchange_public_token(self, public_token):
        return self.credential

    async def accounts(self, credential):
        if self.removed:
            if self.post_remove == "success":
                pass
            else:
                raise PlaidFailure(ErrorCode.DISCONNECTED, self.post_remove)
        elif self.fail_read:
            raise ValueError("synthetic-private-account-payload")
        return SimpleNamespace(
            accounts=(
                SimpleNamespace(
                    account_id="synthetic-private-account",
                    balances=SimpleNamespace(iso_currency_code="USD"),
                ),
            )
        )

    async def stage_update(self, credential):
        return SimpleNamespace(
            added=(
                Transaction(
                    transaction_id="synthetic-private-transaction",
                    account_id="synthetic-private-account",
                    amount=Decimal("0.10"),
                    iso_currency_code="USD",
                    date=date(2026, 12, 12),
                    pending=False,
                    pending_transaction_id=None,
                ),
            ),
            modified=(),
            removed=(),
            pages=1,
            restarts=0,
            transactions_update_status="INITIAL_UPDATE_COMPLETE",
        )

    async def remove_item(self, credential):
        assert credential.item_id == self.credential.item_id
        self.remove_attempts += 1
        if self.fail_remove:
            raise ValueError("synthetic-private-remove-response")
        self.removed = True

    async def aclose(self):
        self.closed = True


@pytest.mark.asyncio
async def test_actual_kernel_path_reports_only_minimized_counts_and_confirmed_disposal():
    client = Client()
    result = await V.verify(Creator(), client)
    assert result["passed"] and result["cleanup"] == "removed"
    assert result["normalized_count"] == 1 and result["quarantined_record_count"] == 0
    assert result["private_envelope_roundtrip"] and result["quarantine_denied_read"]
    assert result["cleanup_envelope_discarded"] and result["removed_token_rejected"]
    assert not result["durable_custody"] and not result["canonical_persistence"]
    assert client.remove_attempts == 1 and client.closed
    assert "synthetic-private" not in json.dumps(result)


@pytest.mark.asyncio
async def test_ambiguous_create_cannot_claim_no_cleanup_need_or_repeat_mutation():
    creator, client = Creator(fail_create=True), Client()
    result = await V.verify(creator, client)
    assert not result["passed"] and result["cleanup"] == "unknown_no_access_token"
    assert creator.calls.count("/sandbox/public_token/create") == 1
    assert client.remove_attempts == 0 and client.closed


@pytest.mark.asyncio
async def test_downstream_failure_still_removes_exact_owned_item_without_secret_output():
    client = Client(fail_read=True)
    result = await V.verify(Creator(), client)
    assert not result["passed"] and result["cleanup"] == "removed"
    assert result["removed_token_rejected"] and client.remove_attempts == 1
    assert "synthetic-private" not in json.dumps(result)


@pytest.mark.asyncio
async def test_kernel_transition_failure_cannot_prevent_independent_disposable_removal():
    client = Client()
    with patch.object(V.PlaidItemVault, "revoke", side_effect=ProviderError(ErrorCode.DENIED)):
        result = await V.verify(Creator(), client)
    assert not result["passed"] and result["kernel_cleanup_failed"]
    assert result["cleanup"] == "removed" and client.remove_attempts == 1
    assert result["removed_token_rejected"] and client.closed


@pytest.mark.asyncio
async def test_failed_remove_stays_unknown_without_receipt_or_false_success():
    client = Client(fail_remove=True)
    result = await V.verify(Creator(), client)
    assert not result["passed"] and result["cleanup"] == "failed_or_unknown"
    assert "cleanup_envelope_discarded" not in result
    assert client.remove_attempts == 1 and client.closed


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["item_expired", "success", "denied", "rate_limit"])
async def test_post_removal_expiry_unrelated_error_or_live_token_is_not_disposal_proof(outcome):
    client = Client(post_remove=outcome)
    result = await V.verify(Creator(), client)
    assert not result["passed"] and not result["removed_token_rejected"]
    assert client.remove_attempts == 1 and client.closed


def test_cli_cannot_read_custody_without_explicit_disposable_local_flags():
    with (
        patch.object(V.sys, "argv", ["verify", "--use-local"]),
        patch.object(V, "helper") as helper,
        redirect_stderr(io.StringIO()),
    ):
        assert V.main() == 2
    helper.assert_not_called()


def test_cli_custody_failure_is_closed_and_never_reaches_provider():
    output = io.StringIO()
    failed = SimpleNamespace(
        ensure_no_cleanup_hold=lambda: None,
        load_credentials=lambda: (_ for _ in ()).throw(ValueError("private")),
    )
    with (
        patch.object(V.sys, "argv", ["verify", "--synthetic-disposable", "--use-local"]),
        patch.object(V, "helper", return_value=failed),
        patch.object(V, "PlaidClient") as client,
        redirect_stdout(output),
    ):
        assert V.main() == 1
    client.assert_not_called()
    assert json.loads(output.getvalue())["error_code"] == "LOCAL_CHECK_FAILED"
    assert "private" not in output.getvalue()


@pytest.mark.asyncio
async def test_fixture_only_readiness_wait_is_bounded_and_never_commits_a_partial_cursor():
    client = Client()
    original = client.stage_update
    calls = []

    async def becoming_ready(credential):
        calls.append(True)
        update = await original(credential)
        if len(calls) == 1:
            update.added = ()
            update.transactions_update_status = "NOT_READY"
        return update

    with (
        patch.object(client, "stage_update", side_effect=becoming_ready),
        patch.object(V.asyncio, "sleep") as sleep,
    ):
        result = await V.verify(Creator(), client)
    assert result["passed"] and result["fixture_readiness_attempts"] == 2
    assert len(calls) == 2 and sleep.await_count == 1
    assert result["normalized_count"] == 1 and client.remove_attempts == 1


@pytest.mark.asyncio
async def test_fixture_readiness_exhaustion_is_not_success_and_still_cleans_up():
    client = Client()
    original = client.stage_update
    calls = []

    async def not_ready(credential):
        calls.append(True)
        update = await original(credential)
        update.added = ()
        update.transactions_update_status = "NOT_READY"
        return update

    with (
        patch.object(client, "stage_update", side_effect=not_ready),
        patch.object(V.asyncio, "sleep") as sleep,
    ):
        result = await V.verify(Creator(), client)
    assert not result["passed"] and result["failure_reason"] == "not_ready"
    assert len(calls) == 3 and sleep.await_count == 2
    assert result["cleanup"] == "removed" and client.remove_attempts == 1


def test_existing_cleanup_hold_denies_before_custody_or_client_creation():
    class Hold(Exception):
        code = "PRIOR_CLEANUP_REQUIRED"

    from unittest.mock import Mock

    probe = SimpleNamespace(
        ensure_no_cleanup_hold=Mock(side_effect=Hold()), load_credentials=Mock()
    )
    output = io.StringIO()
    with (
        patch.object(V.sys, "argv", ["verify", "--synthetic-disposable", "--use-local"]),
        patch.object(V, "helper", return_value=probe),
        patch.object(V, "PlaidClient") as client,
        redirect_stdout(output),
    ):
        assert V.main() == 1
    assert json.loads(output.getvalue())["prior_cleanup_pending"] is True
    assert json.loads(output.getvalue())["cleanup"] == "not_attempted"
    probe.load_credentials.assert_not_called()
    client.assert_not_called()
