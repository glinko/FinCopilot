"""Old-address notice isolation using the real in-memory capture protocol, no provider."""

import asyncio
from uuid import uuid4

import pytest
from test_identity_capture_lifecycle import (
    advance,
    configured,
    lifecycle_harness,
    next_action,
    register,
)
from test_identity_capture_protocol import DENIED, command, envelope, ids, smtp


@pytest.fixture
def old_address(tmp_path):
    parent = lifecycle_harness(tmp_path)
    protocol, cfg, original, clock = configured()
    alias = asyncio.run(register(protocol, cfg, original))
    recovery = next_action(original)
    notice = next_action(recovery, "security_notice")
    for previous, target in ((original, recovery), (recovery, notice)):
        assert asyncio.run(advance(protocol, cfg, previous, target)) == {"ok": True}
    parent._run = str(original.run_id)
    parent._authority = cfg.authority.get_secret_value()
    parent._control = lambda payload: asyncio.run(protocol.control_command(payload))
    actor = str(original.actor_id)
    parent._capture_aliases.add(alias)
    parent._actors[actor] = {"binding": notice.model_dump(mode="json"), "recipient": alias}

    def observe():
        return parent.dispatch({"op": "observe_notice", "actor_handle": actor})

    return protocol, cfg, notice, alias, clock, observe


def test_new_address_confirmation_never_counts_as_an_old_address_notice(old_address):
    protocol, cfg, notice, alias, _, observe = old_address
    replacement = next_action(notice, "contact_change", actor_id=uuid4(), recipient_ref=uuid4())
    other = "owned-replacement@example.invalid"
    asyncio.run(register(protocol, cfg, replacement, other))
    asyncio.run(smtp(protocol, envelope(cfg, other)))
    assert len(asyncio.run(ids(protocol, cfg, replacement))) == 1
    assert observe() == DENIED

    # Even a convincing subject and a synthetic action URL are not delivery proof.
    body = b"Subject: Email changed\r\n\r\nhttps://example.invalid/action?code=synthetic\r\n"
    asyncio.run(smtp(protocol, envelope(cfg, alias, body=body)))
    assert observe() == DENIED
    assert observe() == DENIED


@pytest.mark.parametrize("invalidate", ["expire", "revoke"])
def test_old_address_notice_authority_rechecked_at_consumption(old_address, invalidate):
    protocol, cfg, notice, alias, clock, observe = old_address
    asyncio.run(smtp(protocol, envelope(cfg, alias)))
    assert len(asyncio.run(ids(protocol, cfg, notice))) == 1
    if invalidate == "expire":
        clock.advance((notice.expires_at - clock()).total_seconds())
    else:
        assert asyncio.run(
            command(protocol, cfg, "revoke", binding=notice.model_dump(mode="json"))
        ) == {"ok": True}
    assert observe() == DENIED


def notice_bytes(alias):
    return (
        "From: noreply@example.invalid\r\n"
        f"To: {alias}\r\n"
        "Subject: FinCopilot security notice\r\n"
        "MIME-Version: 1.0\r\n"
        'Content-Type: multipart/alternative;\r\n boundary="notice"\r\n\r\n'
        "--notice\r\n"
        "Content-Type: text/plain; charset=UTF-8\r\n"
        "Content-Transfer-Encoding: 7bit\r\n\r\n"
        "Your FinCopilot email address changed. If this was unexpected, contact support.\r\n"
        "--notice--\r\n"
    ).encode()


@pytest.mark.parametrize(
    "reply",
    [
        b"Reply-To: noreply@example.invalid\r\n",
        b"Reply-To: wrong@example.invalid\r\n",
        b"Reply-To: noreply@example.invalid\r\n" * 2,
        b"Reply-To: noreply@example.invalid, other@example.invalid\r\n",
    ],
)
def test_keycloak_default_reply_to_is_sender_only(old_address, reply):
    protocol, cfg, _, alias, _, observe = old_address
    wire = reply + notice_bytes(alias)
    asyncio.run(smtp(protocol, envelope(cfg, alias, body=wire)))
    if reply == b"Reply-To: noreply@example.invalid\r\n":
        assert observe() == {"ok": True, "notice": "verified_old_contact_notice"}
    else:
        assert observe() == DENIED


def test_private_mime_notice_can_be_attested_exactly_once(old_address):
    protocol, cfg, _, alias, _, observe = old_address
    asyncio.run(smtp(protocol, envelope(cfg, alias, body=notice_bytes(alias))))
    assert observe() == {"ok": True, "notice": "verified_old_contact_notice"}
    assert observe() == DENIED


@pytest.mark.parametrize(
    ("original", "replacement"),
    [
        (b"Subject: ", b"Subject: Extra\r\nSubject: "),
        (b"FinCopilot security notice", b"Other subject"),
        (b"To: ", b"To: wrong@example.invalid, "),
        (b"To: ", b"Cc: other@example.invalid\r\nTo: "),
        (b"To: ", b"Bcc: other@example.invalid\r\nTo: "),
        (b"noreply@", b"other@"),
        (b"text/plain", b"text/html"),
        (b"charset=UTF-8", b'charset=UTF-8; name="payload"'),
        (b"UTF-8", b"UTF-8\r\nContent-Disposition: attachment"),
        (b"UTF-8", b"ascii"),
        (b"contact support.", b"contact support. https://example.invalid/private"),
        (b"--notice--", b"--notice\r\nContent-Type: text/html\r\n\r\nextra\r\n--notice--"),
        (b"--notice--", b"--notice--\r\nunexpected"),
        (b"--notice--", b""),
    ],
)
def test_notice_rejects_altered_or_ambiguous_mail(old_address, original, replacement):
    protocol, cfg, _, alias, _, observe = old_address
    wire = notice_bytes(alias).replace(original, replacement)
    asyncio.run(smtp(protocol, envelope(cfg, alias, body=wire)))
    assert observe() == DENIED
