"""L0 capture transport oracles; these never prove issuer verification or delivery."""

import asyncio
import hashlib
import socket
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fincopilot_api.identity_capture import (
    CaptureBinding,
    CaptureConfig,
    CaptureDenied,
    CaptureInbox,
    CaptureSimulation,
    new_capture_authority,
)
from fincopilot_api.identity_enrollment import (
    DeliveryRequest,
    DeliveryResult,
    DeliveryUnavailable,
    select_delivery_port,
    validate_delivery_result,
)
from pydantic import SecretStr

NOW = datetime(2026, 12, 12, 12, tzinfo=timezone.utc)
RECIPIENT = SecretStr("owned-synthetic-recipient@example.invalid")
CONTENT = SecretStr("private-synthetic-action-content")


def assert_no_secret_text(secrets, text):
    # Keep even a failing assertion from reflecting a random runtime capability.
    leaked = any(secret.get_secret_value() in text for secret in secrets)
    assert not leaked, "Secret material leaked through minimized output"


@dataclass
class Clock:
    value: datetime = NOW

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


def config(**changes):
    return CaptureConfig(
        **{
            "app_env": "development",
            "data_mode": "synthetic",
            "mode": "capture",
            "run_id": uuid4(),
            "instance_nonce": "a" * 32,
            "fixture_authorized": True,
            **changes,
        }
    )


def binding(current, **changes):
    return CaptureBinding(
        **{
            "run_id": current.run_id,
            "actor_id": uuid4(),
            "tenant_id": uuid4(),
            "recipient_ref": uuid4(),
            "purpose": "email_verification",
            "attempt_id": uuid4(),
            "browser_binding": "b" * 64,
            "generation": uuid4(),
            "issued_at": NOW,
            "expires_at": NOW + timedelta(seconds=120),
            **changes,
        }
    )


def request(bound, **changes):
    return DeliveryRequest(
        **{
            "request_id": uuid4(),
            "tenant_id": bound.tenant_id,
            "run_id": bound.run_id,
            "attempt_id": bound.attempt_id,
            "recipient_ref": bound.recipient_ref,
            "purpose": bound.purpose,
            "mode": "capture",
            "idempotency_key": uuid4(),
            "issued_at": bound.issued_at,
            "expires_at": bound.expires_at,
            **changes,
        }
    )


def setup(*, current=None, sleep=None, **changes):
    configured, clock, authority = config(**changes), Clock(), new_capture_authority()
    arguments = {"clock": clock, "is_current": current or (lambda _: True)}
    if sleep is not None:
        arguments["sleep"] = sleep
    inbox = CaptureInbox(configured, authority, **arguments)
    return inbox, binding(configured), authority, clock


async def registered(*, current=None, sleep=None, **changes):
    inbox, bound, authority, clock = setup(current=current, sleep=sleep, **changes)
    await inbox.register(bound, recipient=RECIPIENT, authority=authority)
    return inbox, bound, authority, clock


async def capture(inbox, bound, authority, *, value=None, simulation=None, content=CONTENT):
    arguments = {"authority": authority}
    if simulation is not None:
        arguments["simulation"] = simulation
    port = inbox.delivery_port(bound, **arguments)
    value = value or request(bound)
    result = await port.send(value, recipient=RECIPIENT, content=content)
    validate_delivery_result(value, result)
    return value, result


@pytest.mark.parametrize(
    "changes",
    [
        {"app_env": "production"},
        {"app_env": "review"},
        {"data_mode": "real"},
        {"mode": "real"},
        {"fixture_authorized": False},
        {"fixture_authorized": 1},
        {"instance_nonce": "A" * 32},
        {"instance_nonce": "a" * 31},
        {"instance_nonce": "g" * 32},
        {"ttl_seconds": 0},
        {"ttl_seconds": 601},
        {"ttl_seconds": True},
        {"max_records": 0},
        {"max_records": 33},
        {"max_content_bytes": 0},
        {"max_content_bytes": 65537},
        {"max_access_failures": 0},
        {"max_access_failures": 33},
    ],
)
def test_capture_configuration_rejects_live_mixing_and_unbounded_resources(changes):
    with pytest.raises(ValueError):
        config(**changes)


def test_runtime_capture_authority_is_random_secret_and_current_predicate_is_mandatory():
    values = [new_capture_authority() for _ in range(16)]
    assert all(isinstance(value, SecretStr) for value in values)
    digests = {hashlib.sha256(value.get_secret_value().encode()).digest() for value in values}
    assert len(digests) == len(values)
    assert all(len(value.get_secret_value()) >= 40 for value in values)
    for value in values:
        assert_no_secret_text([value], repr(value))
    with pytest.raises(TypeError):
        CaptureInbox(config(), values[0], clock=Clock())


@pytest.mark.parametrize("seconds", [0, -1, 601])
def test_capture_binding_lifetime_is_bounded_and_no_extra_authority_claim_is_accepted(seconds):
    with pytest.raises(ValueError):
        binding(config(), expires_at=NOW + timedelta(seconds=seconds))
    with pytest.raises(ValueError):
        binding(config(), role="tenant_admin")


async def test_authority_is_rechecked_at_private_read_and_callback_errors_are_sanitized():
    active = True

    def current(_):
        if active == "error":
            raise RuntimeError("private-authority-error-marker")
        return active

    inbox, bound, authority, _ = await registered(current=current)
    value, _ = await capture(inbox, bound, authority)
    active = False
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)
    active = "error"
    with pytest.raises(CaptureDenied) as error:
        await inbox.read(value.request_id, binding=bound, authority=authority)
    assert "private-authority-error-marker" not in str(error.value)
    await inbox.close(authority=authority)


async def test_capture_receipt_is_not_verification_enrollment_or_an_authorization_grant(caplog):
    inbox, bound, authority, _ = await registered()
    value, result = await capture(inbox, bound, authority)
    assert result.outcome == "captured" and result.mode == "capture"
    assert set(result.model_dump()) == {"request_id", "mode", "outcome", "retry_after_seconds"}
    private = await inbox.read(value.request_id, binding=bound, authority=authority)
    assert private.recipient.get_secret_value() == RECIPIENT.get_secret_value()
    assert private.content.get_secret_value() == CONTENT.get_secret_value()
    secrets = (RECIPIENT, CONTENT, authority)
    for text in (repr(private), repr(result), result.model_dump_json(), caplog.text):
        assert_no_secret_text(secrets, text)
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)
    # Reading a transport capture consumes only that capture, never an issuer
    # action token. No verified identity/membership assertion is made here.
    assert not {"verified", "email_verified", "membership", "financial_consent"} & set(
        result.model_dump()
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"run_id": uuid4()},
        {"actor_id": uuid4()},
        {"tenant_id": uuid4()},
        {"recipient_ref": uuid4()},
        {"purpose": "password_recovery"},
        {"attempt_id": uuid4()},
        {"browser_binding": "c" * 64},
        {"generation": uuid4()},
    ],
)
async def test_private_lookup_checks_every_binding_axis_not_only_a_known_record_id(changes):
    inbox, bound, authority, _ = await registered()
    value, _ = await capture(inbox, bound, authority)
    forged = bound.model_copy(update=changes)
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=forged, authority=authority)
    private = await inbox.read(value.request_id, binding=bound, authority=authority)
    assert private.content.get_secret_value() == CONTENT.get_secret_value()


async def test_wrong_authority_record_guess_and_wrong_recipient_are_denied_without_secret_echo():
    inbox, bound, authority, _ = await registered()
    value, _ = await capture(inbox, bound, authority)
    with pytest.raises(CaptureDenied) as error:
        await inbox.read(value.request_id, binding=bound, authority=new_capture_authority())
    with pytest.raises(CaptureDenied):
        await inbox.read(uuid4(), binding=bound, authority=authority)
    with pytest.raises(CaptureDenied):
        await inbox.register(
            bound, recipient=SecretStr("other@example.invalid"), authority=authority
        )
    assert CONTENT.get_secret_value() not in str(error.value)
    private = await inbox.read(value.request_id, binding=bound, authority=authority)
    assert private.recipient.get_secret_value() == RECIPIENT.get_secret_value()


@pytest.mark.parametrize(
    "changes",
    [
        {"run_id": uuid4()},
        {"tenant_id": uuid4()},
        {"recipient_ref": uuid4()},
        {"purpose": "password_recovery"},
        {"attempt_id": uuid4()},
        {"mode": "real"},
    ],
)
async def test_delivery_request_must_match_the_current_private_bound_attempt(changes):
    inbox, bound, authority, _ = await registered()
    with pytest.raises(CaptureDenied):
        await capture(inbox, bound, authority, value=request(bound, **changes))


@pytest.mark.parametrize(
    "changes",
    [
        {"issued_at": NOW - timedelta(seconds=1)},
        {"issued_at": NOW + timedelta(seconds=1)},
        {"expires_at": NOW + timedelta(seconds=121)},
    ],
)
async def test_delivery_timestamps_cannot_widen_the_registered_attempt(changes):
    inbox, bound, authority, _ = await registered()
    with pytest.raises(CaptureDenied):
        await capture(inbox, bound, authority, value=request(bound, **changes))


async def test_clock_rollback_and_shorter_inbox_lifetime_fail_closed():
    inbox, bound, authority, clock = await registered(ttl_seconds=5)
    value, _ = await capture(inbox, bound, authority)
    clock.advance(-1)
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)
    clock.advance(6)
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)
    await inbox.close(authority=authority)


async def test_identical_concurrent_delivery_is_idempotent_and_charged_once():
    inbox, bound, authority, _ = await registered(max_records=1)
    value = request(bound)
    results = await asyncio.gather(
        *(capture(inbox, bound, authority, value=value) for _ in range(12))
    )
    assert all(result == results[0][1] for _, result in results)
    assert results[0][1].outcome == "captured"
    private = await inbox.read(value.request_id, binding=bound, authority=authority)
    assert private.content.get_secret_value() == CONTENT.get_secret_value()
    _, repeated = await capture(inbox, bound, authority, value=value)
    assert repeated == results[0][1]
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)


@pytest.mark.parametrize("changed", ["request_id", "content", "idempotency_key"])
async def test_idempotency_conflict_cannot_replace_or_reveal_the_original_capture(changed):
    inbox, bound, authority, _ = await registered()
    value, _ = await capture(inbox, bound, authority)
    conflicting = value.model_copy(update={changed: uuid4()}) if changed != "content" else value
    with pytest.raises(CaptureDenied):
        await capture(
            inbox,
            bound,
            authority,
            value=conflicting,
            content=SecretStr("changed-private-content") if changed == "content" else CONTENT,
        )
    private = await inbox.read(value.request_id, binding=bound, authority=authority)
    assert private.content.get_secret_value() == CONTENT.get_secret_value()


async def test_purging_expired_secrets_never_replenishes_the_delivery_attempt_budget():
    inbox, bound, authority, clock = await registered(max_records=2)
    first = request(bound, expires_at=NOW + timedelta(seconds=10))
    second = request(bound, expires_at=NOW + timedelta(seconds=10))
    await capture(inbox, bound, authority, value=first)
    await capture(inbox, bound, authority, value=second)
    clock.advance(10)
    assert await inbox.purge(authority=authority) == 2
    with pytest.raises(CaptureDenied):
        await capture(inbox, bound, authority)
    with pytest.raises(CaptureDenied):
        await inbox.read(first.request_id, binding=bound, authority=authority)


async def test_expiry_and_reissue_do_not_reset_the_bounded_delivery_budget():
    inbox, bound, authority, clock = await registered(max_records=2)
    first, _ = await capture(inbox, bound, authority)
    second_binding = bound.model_copy(update={"attempt_id": uuid4(), "generation": uuid4()})
    await inbox.register(second_binding, recipient=RECIPIENT, authority=authority)
    with pytest.raises(CaptureDenied):
        await inbox.read(first.request_id, binding=bound, authority=authority)
    second, _ = await capture(inbox, second_binding, authority)
    clock.advance(120)
    with pytest.raises(CaptureDenied):
        await inbox.read(second.request_id, binding=second_binding, authority=authority)
    fresh = second_binding.model_copy(
        update={
            "attempt_id": uuid4(),
            "generation": uuid4(),
            "issued_at": clock(),
            "expires_at": clock() + timedelta(seconds=120),
        }
    )
    with pytest.raises(CaptureDenied):
        await inbox.register(fresh, recipient=RECIPIENT, authority=authority)


async def test_access_guess_budget_survives_new_record_ids_and_attempts_but_owner_can_cleanup():
    inbox, bound, authority, _ = await registered(max_access_failures=2)
    value, _ = await capture(inbox, bound, authority)
    for _ in range(2):
        with pytest.raises(CaptureDenied):
            await inbox.read(uuid4(), binding=bound, authority=new_capture_authority())
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)
    await inbox.close(authority=authority)


@pytest.mark.parametrize("kind", ["drop", "failure", "rate_limit", "unknown"])
async def test_failure_simulation_reports_truthfully_without_creating_a_readable_capture(kind):
    inbox, bound, authority, _ = await registered(max_records=1)
    simulation = CaptureSimulation(kind=kind, retry_after_seconds=7)
    value, result = await capture(
        inbox,
        bound,
        authority,
        simulation=simulation,
    )
    assert (
        result.outcome
        == {
            "drop": "unknown",
            "unknown": "unknown",
            "failure": "unavailable",
            "rate_limit": "rate_limited",
        }[kind]
    )
    assert result.retry_after_seconds == 7
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)
    _, repeated = await capture(inbox, bound, authority, value=value, simulation=simulation)
    assert repeated == result
    with pytest.raises(CaptureDenied):
        await capture(inbox, bound, authority, simulation=simulation)


async def test_delay_preserves_private_delivery_without_changing_a_verifier_or_opening_a_network():
    calls = []

    async def sleep(seconds):
        calls.append(seconds)

    inbox, bound, authority, _ = await registered(sleep=sleep)
    value, result = await capture(
        inbox, bound, authority, simulation=CaptureSimulation(kind="delay", delay_seconds=2)
    )
    assert calls == [2] and result.outcome == "captured"
    private = await inbox.read(value.request_id, binding=bound, authority=authority)
    assert private.content.get_secret_value() == CONTENT.get_secret_value()


async def test_delayed_delivery_rechecks_current_authority_after_the_await():
    entered, resume = asyncio.Event(), asyncio.Event()
    active = True

    async def sleep(seconds):
        assert seconds == 1
        entered.set()
        await resume.wait()

    inbox, bound, authority, _ = await registered(current=lambda _: active, sleep=sleep)
    value = request(bound)
    task = asyncio.create_task(
        capture(
            inbox,
            bound,
            authority,
            value=value,
            simulation=CaptureSimulation(kind="delay", delay_seconds=1),
        )
    )
    await entered.wait()
    active = False
    resume.set()
    with pytest.raises(CaptureDenied):
        await task
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)


async def test_concurrent_delayed_duplicates_cannot_outlive_revoke_or_restore_access():
    entered, resume = asyncio.Event(), asyncio.Event()

    async def sleep(_):
        entered.set()
        await resume.wait()

    inbox, bound, authority, _ = await registered(sleep=sleep)
    value = request(bound)
    simulation = CaptureSimulation(kind="delay", delay_seconds=1)
    tasks = [
        asyncio.create_task(capture(inbox, bound, authority, value=value, simulation=simulation))
        for _ in range(3)
    ]
    await entered.wait()
    await inbox.revoke(bound, authority=authority)
    resume.set()
    results = await asyncio.gather(*tasks, return_exceptions=True)
    assert all(isinstance(result, CaptureDenied) for result in results)
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)


async def test_mutating_a_callers_request_during_delay_cannot_rebind_the_capture_or_receipt():
    entered, resume = asyncio.Event(), asyncio.Event()

    async def sleep(_):
        entered.set()
        await resume.wait()

    inbox, bound, authority, _ = await registered(sleep=sleep)
    value = request(bound)
    original = value.model_copy(deep=True)
    port = inbox.delivery_port(
        bound, authority=authority, simulation=CaptureSimulation(kind="delay", delay_seconds=1)
    )
    task = asyncio.create_task(port.send(value, recipient=RECIPIENT, content=CONTENT))
    await entered.wait()
    value.request_id, value.tenant_id, value.mode = uuid4(), uuid4(), "real"
    resume.set()
    result = await task
    validate_delivery_result(original, result)
    assert result.request_id == original.request_id and result.outcome == "captured"
    private = await inbox.read(original.request_id, binding=bound, authority=authority)
    assert private.content.get_secret_value() == CONTENT.get_secret_value()
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)


async def test_cancelled_primary_delivery_unblocks_a_duplicate_without_inventing_capture_success():
    entered, resume = asyncio.Event(), asyncio.Event()

    async def sleep(_):
        entered.set()
        await resume.wait()

    inbox, bound, authority, _ = await registered(sleep=sleep)
    value = request(bound)
    port = inbox.delivery_port(
        bound, authority=authority, simulation=CaptureSimulation(kind="delay", delay_seconds=1)
    )
    primary = asyncio.create_task(port.send(value, recipient=RECIPIENT, content=CONTENT))
    await entered.wait()
    duplicate = asyncio.create_task(port.send(value, recipient=RECIPIENT, content=CONTENT))
    primary.cancel()
    with pytest.raises(asyncio.CancelledError):
        await primary
    result = await duplicate
    assert result.outcome == "unknown" and result.retry_after_seconds is not None
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)


async def test_failed_simulation_cannot_be_reissued_as_a_success_with_the_same_idempotency_key():
    inbox, bound, authority, _ = await registered()
    value, result = await capture(
        inbox, bound, authority, simulation=CaptureSimulation(kind="failure")
    )
    assert result.outcome == "unavailable"
    with pytest.raises(CaptureDenied):
        await capture(inbox, bound, authority, value=value)


async def test_revocation_expiry_and_close_reject_previously_constructed_delivery_ports():
    inbox, bound, authority, clock = await registered()
    port = inbox.delivery_port(bound, authority=authority)
    await inbox.revoke(bound, authority=authority)
    with pytest.raises(CaptureDenied):
        await port.send(request(bound), recipient=RECIPIENT, content=CONTENT)
    other, other_binding, other_authority, _ = await registered()
    other_request, _ = await capture(other, other_binding, other_authority)
    await inbox.close(authority=authority)
    private = await other.read(
        other_request.request_id, binding=other_binding, authority=other_authority
    )
    assert private.content.get_secret_value() == CONTENT.get_secret_value()
    expired, expired_binding, expired_authority, expired_clock = await registered()
    expired_port = expired.delivery_port(expired_binding, authority=expired_authority)
    expired_clock.advance(120)
    with pytest.raises(CaptureDenied):
        await expired_port.send(request(expired_binding), recipient=RECIPIENT, content=CONTENT)
    clock.advance(600)
    with pytest.raises(CaptureDenied):
        await port.send(request(bound), recipient=RECIPIENT, content=CONTENT)


async def test_wrong_cleanup_authority_cannot_discard_a_current_owned_capture():
    inbox, bound, authority, _ = await registered()
    value, _ = await capture(inbox, bound, authority)
    with pytest.raises(CaptureDenied):
        await inbox.close(authority=new_capture_authority())
    private = await inbox.read(value.request_id, binding=bound, authority=authority)
    assert private.content.get_secret_value() == CONTENT.get_secret_value()


@pytest.mark.parametrize("content", ["x" * 65537, "€" * 22000])
async def test_capture_size_bound_counts_encoded_bytes_and_preserves_a_previous_valid_record(
    content,
):
    inbox, bound, authority, _ = await registered()
    value, _ = await capture(inbox, bound, authority)
    with pytest.raises(CaptureDenied):
        await capture(inbox, bound, authority, content=SecretStr(content))
    private = await inbox.read(value.request_id, binding=bound, authority=authority)
    assert private.content.get_secret_value() == CONTENT.get_secret_value()


async def test_capture_delivery_and_private_read_never_open_a_network_or_resolver(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("Capture transport attempted network access")

    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(socket.socket, "connect", denied)
    inbox, bound, authority, _ = await registered()
    value, result = await capture(inbox, bound, authority)
    assert result.outcome == "captured"
    private = await inbox.read(value.request_id, binding=bound, authority=authority)
    assert private.content.get_secret_value() == CONTENT.get_secret_value()


async def test_selected_real_adapter_failure_never_falls_back_to_the_capture_port():
    inbox, bound, authority, _ = await registered()
    port = inbox.delivery_port(bound, authority=authority)

    class RealUnavailable:
        async def send(self, value, *, recipient, content):
            raise DeliveryUnavailable("Selected real adapter unavailable")

    value = request(bound, mode="real")
    with pytest.raises(DeliveryUnavailable):
        await select_delivery_port("real", capture=port, real=RealUnavailable()).send(
            value, recipient=RECIPIENT, content=CONTENT
        )
    with pytest.raises(DeliveryUnavailable):
        select_delivery_port("real", capture=port, real=None)
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)


@pytest.mark.parametrize("mode", ["capture", "real"])
async def test_shared_delivery_contract_requires_correlation_and_truthful_adapter_mode(mode):
    inbox, bound, authority, _ = await registered()

    class FutureRealContractFixture:
        async def send(self, value, *, recipient, content):
            assert isinstance(recipient, SecretStr) and isinstance(content, SecretStr)
            return DeliveryResult(request_id=value.request_id, mode="real", outcome="accepted")

    port = select_delivery_port(
        mode,
        capture=inbox.delivery_port(bound, authority=authority),
        real=FutureRealContractFixture(),
    )
    value = request(bound, mode=mode)
    result = await port.send(value, recipient=RECIPIENT, content=CONTENT)
    validate_delivery_result(value, result)
    assert result.outcome == ("captured" if mode == "capture" else "accepted")
    assert set(result.model_dump()) == {"request_id", "mode", "outcome", "retry_after_seconds"}
    with pytest.raises(DeliveryUnavailable):
        validate_delivery_result(value, result.model_copy(update={"request_id": uuid4()}))
    # The same L0 port contract runs against actual capture and an isolated
    # future-real fixture. It neither connects a real sender nor proves L2.
