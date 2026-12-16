"""L0 private inbox only. No SMS transport, OTP verifier or identity issuance."""

import asyncio
import secrets
from uuid import uuid4

import pytest
from fincopilot_api.identity_capture import CapturedContent, CaptureDenied
from pydantic import SecretStr
from test_identity_capture import assert_no_secret_text, request, setup

PHONE = SecretStr("+12025550123")


def attempt(bound, purpose):
    return bound.model_copy(
        update={"purpose": purpose, "attempt_id": uuid4(), "generation": uuid4()}
    )


async def issue(inbox, bound, authority):
    await inbox.register(bound, recipient=PHONE, authority=authority)
    payload = SecretStr(secrets.token_urlsafe(24))
    value = request(bound)
    port = inbox.delivery_port(bound, authority=authority)
    result = await port.send(value, recipient=PHONE, content=payload)
    assert result.mode == "capture" and result.outcome == "captured"
    return value, result, payload


@pytest.mark.parametrize("purpose", ["phone_verification", "phone_recovery"])
async def test_phone_capture_consumption_serializes_without_disclosing_content(purpose, caplog):
    inbox, base, authority, _ = setup()
    bound = attempt(base, purpose)
    value, receipt, payload = await issue(inbox, bound, authority)
    reads = await asyncio.gather(
        *(inbox.read(value.request_id, binding=bound, authority=authority) for _ in range(4)),
        return_exceptions=True,
    )
    (captured,) = [item for item in reads if isinstance(item, CapturedContent)]
    assert sum(isinstance(item, CaptureDenied) for item in reads) == 3
    assert captured.recipient == PHONE and captured.content == payload
    assert set(receipt.model_dump()) == {"request_id", "mode", "outcome", "retry_after_seconds"}
    for text in (
        repr(reads),
        captured.model_dump_json(),
        receipt.model_dump_json(),
        value.model_dump_json(),
        caplog.text,
    ):
        assert_no_secret_text((PHONE, payload, authority), text)


async def test_phone_replacement_supersedes_only_same_purpose_and_preserves_global_bound():
    inbox, base, authority, clock = setup(max_records=3)
    verification = attempt(base, "phone_verification")
    recovery = attempt(base, "phone_recovery")
    newer = attempt(base, "phone_verification")
    first, _, _ = await issue(inbox, verification, authority)
    second, _, recovery_payload = await issue(inbox, recovery, authority)
    with pytest.raises(CaptureDenied):
        await inbox.read(first.request_id, binding=recovery, authority=authority)
    with pytest.raises(CaptureDenied):
        await inbox.read(second.request_id, binding=verification, authority=authority)
    third, _, _ = await issue(inbox, newer, authority)
    with pytest.raises(CaptureDenied):
        await inbox.read(first.request_id, binding=verification, authority=authority)
    retained = await inbox.read(second.request_id, binding=recovery, authority=authority)
    assert retained.content == recovery_payload
    with pytest.raises(CaptureDenied):
        await inbox.register(attempt(base, "phone_recovery"), recipient=PHONE, authority=authority)
    clock.advance(120)
    with pytest.raises(CaptureDenied):
        await inbox.read(third.request_id, binding=newer, authority=authority)


async def test_phone_guess_budget_survives_purpose_and_attempt_changes():
    inbox, base, authority, _ = setup(max_access_failures=2)
    for purpose in ("phone_verification", "phone_recovery"):
        bound = attempt(base, purpose)
        value, _, _ = await issue(inbox, bound, authority)
        with pytest.raises(CaptureDenied):
            await inbox.read(uuid4(), binding=bound, authority=authority)
    with pytest.raises(CaptureDenied):
        await inbox.read(value.request_id, binding=bound, authority=authority)
