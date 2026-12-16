"""Owned private action transitions only; never issuer/password verification."""

import asyncio
from uuid import uuid4

import pytest
from fincopilot_api.identity_capture_protocol import CaptureProtocol, ProtocolConfig
from pydantic import SecretStr, ValidationError
from test_identity_capture import Clock, binding, config
from test_identity_capture_harness import HARNESS, IDENTITY, IMAGE, NONCE, PROJECT, ROOT
from test_identity_capture_protocol import BODY, DENIED, command, envelope, ids, smtp


def configured(*, enabled=True, records=32, sleep=None):
    capture = config(max_records=records)
    value = ProtocolConfig(
        capture=capture,
        authority=SecretStr("a" * 43),
        smtp_username=SecretStr("b" * 22),
        smtp_password=SecretStr("c" * 43),
        email_lifecycle=enabled,
    )
    clock = Clock()
    return (
        CaptureProtocol(value, clock=clock, **({"sleep": sleep} if sleep else {})),
        value,
        binding(capture),
        clock,
    )


def next_action(bound, purpose="password_recovery", **changes):
    return bound.model_copy(
        update={
            "attempt_id": uuid4(),
            "generation": uuid4(),
            "purpose": purpose,
            **changes,
        }
    )


async def register(protocol, cfg, bound, alias="owned-lifecycle@example.invalid"):
    assert await command(
        protocol, cfg, "register", binding=bound.model_dump(mode="json"), recipient=alias
    ) == {"ok": True}
    return alias


async def advance(protocol, cfg, old, new, alias="owned-lifecycle@example.invalid"):
    return await command(
        protocol,
        cfg,
        "advance",
        binding=old.model_dump(mode="json"),
        next_binding=new.model_dump(mode="json"),
        recipient=alias,
    )


async def test_default_fixture_has_no_action_transition_command():
    protocol, cfg, bound, _ = configured(enabled=False)
    alias = await register(protocol, cfg, bound)
    assert await advance(protocol, cfg, bound, next_action(bound)) == DENIED
    await smtp(protocol, envelope(cfg, alias))
    assert len(await ids(protocol, cfg, bound)) == 1


@pytest.mark.parametrize("enabled", ["true", "false", 1, None])
def test_lifecycle_optin_requires_exact_boolean(enabled):
    with pytest.raises(ValidationError):
        configured(enabled=enabled)


async def test_transition_keeps_recipient_budgets_and_stales_previous_content():
    protocol, cfg, old, _ = configured()
    alias = await register(protocol, cfg, old)
    await smtp(protocol, envelope(cfg, alias))
    old_ids = await ids(protocol, cfg, old)
    new = next_action(old)
    assert await advance(protocol, cfg, old, new) == {"ok": True}
    assert (
        await command(
            protocol, cfg, "read", binding=old.model_dump(mode="json"), request_id=old_ids[0]
        )
        == DENIED
    )
    assert all(
        entry.content is None and entry.recipient is None
        for entry in protocol.inbox._entries.values()
    )
    assert await ids(protocol, cfg, new) == []
    await smtp(
        protocol,
        envelope(cfg, alias, body=BODY.replace(b"Synthetic action", b"Synthetic recovery")),
    )
    new_ids = await ids(protocol, cfg, new)
    content = await command(
        protocol, cfg, "read", binding=new.model_dump(mode="json"), request_id=new_ids[0]
    )
    assert content["ok"] is True and content["recipient"] == alias
    stats = await command(protocol, cfg, "stats")
    assert stats["used_attempts"] == 2 and stats["remaining_attempts"] == 30
    assert len(protocol.inbox._leases) == 2  # Disposal never frees aggregate registration budget.


@pytest.mark.parametrize(
    "field",
    [
        "run_id",
        "actor_id",
        "tenant_id",
        "recipient_ref",
        "browser_binding",
        "expires_at",
        "attempt_id",
        "generation",
        "purpose",
    ],
)
async def test_transition_cannot_change_identity_browser_deadline_or_reuse_attempt(field):
    protocol, cfg, old, _ = configured()
    await register(protocol, cfg, old)
    change = uuid4()
    if field == "browser_binding":
        change = "d" * 64
    elif field == "expires_at":
        change = old.expires_at.replace(year=2027)
    elif field in {"attempt_id", "generation"}:
        change = getattr(old, field)
    elif field == "purpose":
        change = "tenant_invitation"
    proposed = (
        next_action(old, **{field: change}) if field != "purpose" else next_action(old, change)
    )
    assert await advance(protocol, cfg, old, proposed) == DENIED
    assert await command(protocol, cfg, "status", binding=old.model_dump(mode="json")) == {
        "ok": True,
        "request_ids": [],
    }


async def test_capacity_is_not_reset_by_purpose_transition_or_consumption():
    protocol, cfg, old, _ = configured(records=2)
    alias = await register(protocol, cfg, old)
    await smtp(protocol, envelope(cfg, alias))
    new = next_action(old)
    assert await advance(protocol, cfg, old, new) == {"ok": True}
    await smtp(protocol, envelope(cfg, alias))
    new_ids = await ids(protocol, cfg, new)
    assert (
        await command(
            protocol, cfg, "read", binding=new.model_dump(mode="json"), request_id=new_ids[0]
        )
    )["ok"] is True
    assert await advance(protocol, cfg, new, next_action(new, "security_notice")) == DENIED
    stats = await command(protocol, cfg, "stats")
    assert stats["used_attempts"] == 2 and stats["remaining_attempts"] == 0
    assert await command(protocol, cfg, "close") == {"ok": True}


async def test_delayed_old_action_cannot_capture_after_trusted_transition():
    entered, release = asyncio.Event(), asyncio.Event()

    async def sleep(_seconds):
        entered.set()
        await release.wait()

    protocol, cfg, old, _ = configured(sleep=sleep)
    alias = await register(protocol, cfg, old)
    assert await command(protocol, cfg, "simulate", kind="delay") == {"ok": True, "kind": "delay"}
    pending = asyncio.create_task(smtp(protocol, envelope(cfg, alias)))
    await entered.wait()
    new = next_action(old)
    assert await advance(protocol, cfg, old, new) == {"ok": True}
    release.set()
    await pending
    assert await ids(protocol, cfg, new) == []
    assert all(entry.content is None for entry in protocol.inbox._entries.values())


async def test_concurrent_private_transitions_cannot_both_replace_same_action():
    protocol, cfg, old, _ = configured()
    await register(protocol, cfg, old)
    replies = await asyncio.gather(
        advance(protocol, cfg, old, next_action(old)),
        advance(protocol, cfg, old, next_action(old)),
    )
    assert replies.count({"ok": True}) == 1 and replies.count(DENIED) == 1
    assert len(protocol.inbox._leases) == 2
    assert len(protocol._active) == 1


def test_harness_transition_is_defaultoff_and_rejects_caller_selected_recipient():
    value = {"op": "advance", "actor_handle": str(uuid4()), "purpose": "password_recovery"}
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.validate_command(value)
    assert HARNESS.validate_command(value, email_lifecycle=True) == value
    for extra in (
        {"recipient": "other@example.invalid"},
        {"next_binding": {}},
        {"command": "arbitrary"},
    ):
        with pytest.raises(HARNESS.CaptureHarnessError):
            HARNESS.validate_command({**value, **extra}, email_lifecycle=True)


def lifecycle_harness(tmp_path):
    current = HARNESS.CaptureHarness(
        root=ROOT,
        private=tmp_path,
        project=PROJECT,
        nonce=NONCE,
        image_id=IMAGE,
        fingerprint="e" * 64,
        values={},
        compose_file=tmp_path / "compose.json",
        env_file=tmp_path / "synthetic.env",
        docker=lambda *_args, **_kwargs: "",
        ownership=lambda: None,
        email_lifecycle=True,
    )
    current._guard = lambda: None
    current._started = True
    return current


def test_harness_mints_transition_privately_and_only_publishes_success(tmp_path):
    current = lifecycle_harness(tmp_path)
    old = binding(config()).model_dump(mode="json")
    actor = str(uuid4())
    row = {"binding": old, "recipient": "owned-lifecycle@example.invalid"}
    current._actors[actor] = row
    sent = []
    current._control = lambda value: sent.append(value) or {"ok": True}
    assert current.dispatch(
        {"op": "advance", "actor_handle": actor, "purpose": "password_recovery"}
    ) == {"ok": True}
    assert sent[0]["binding"] is old and sent[0]["recipient"] == row["recipient"]
    assert row["binding"]["purpose"] == "password_recovery"
    for field in (
        "run_id",
        "actor_id",
        "tenant_id",
        "recipient_ref",
        "browser_binding",
        "expires_at",
    ):
        assert row["binding"][field] == old[field]
    assert row["binding"]["attempt_id"] != old["attempt_id"]
    before = row["binding"]
    current._control = lambda _: DENIED
    assert (
        current.dispatch({"op": "advance", "actor_handle": actor, "purpose": "security_notice"})
        == DENIED
    )
    assert row["binding"] is before


def test_old_address_mail_is_consumed_privately_once_without_returning_content(tmp_path):
    current = lifecycle_harness(tmp_path)
    protocol, cfg, original, _ = configured()
    alias = asyncio.run(register(protocol, cfg, original))
    recovery = next_action(original)
    notice = next_action(recovery, "security_notice")
    for previous, target in ((original, recovery), (recovery, notice)):
        assert asyncio.run(advance(protocol, cfg, previous, target)) == {"ok": True}
    actor = str(original.actor_id)
    current._run = str(original.run_id)
    current._authority = cfg.authority.get_secret_value()
    current._capture_aliases.add(alias)
    current._actors[actor] = {"binding": notice.model_dump(mode="json"), "recipient": alias}
    current._control = lambda value: asyncio.run(protocol.control_command(value))
    observe = {"op": "observe_notice", "actor_handle": actor}
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.validate_command(observe)
    assert current.dispatch(observe) == DENIED
    asyncio.run(smtp(protocol, envelope(cfg, alias)))
    (request_id,) = asyncio.run(ids(protocol, cfg, notice))
    for value in (
        {**observe, "request_id": request_id},
        {**observe, "recipient": alias},
        {**observe, "op": "captures"},
        {**observe, "op": "read", "request_id": request_id, "consume": False},
    ):
        assert current.dispatch(value) == DENIED
    assert current.dispatch(observe) == DENIED
    assert current.dispatch(observe) == DENIED


def test_notice_denies_wrong_scope_or_ambiguous_and_mismatched_receipts(tmp_path):
    current = lifecycle_harness(tmp_path)
    actor, request_id = str(uuid4()), str(uuid4())
    alias = "owned-lifecycle@example.invalid"
    row = binding(config(), purpose="security_notice").model_dump(mode="json")
    current._actors[actor] = {"binding": row, "recipient": alias}
    observe = {"op": "observe_notice", "actor_handle": actor}
    calls = []
    current._control = lambda payload: calls.append(payload) or DENIED
    assert current.dispatch(observe) == DENIED
    current._run = row["run_id"]
    current._capture_aliases.add(alias)
    assert current.dispatch(observe) == DENIED
    row["actor_id"] = actor
    row["purpose"] = "contact_change"
    assert current.dispatch(observe) == DENIED
    assert not calls
    row["purpose"] = "security_notice"
    status = {"ok": True, "request_ids": [request_id]}
    message = {"ok": True, "request_id": request_id, "recipient": alias, "content": "private"}
    for override in (
        {"recipient": "other@example.invalid"},
        {"request_id": str(uuid4())},
        {"content": ""},
        {"content": "a" * 65537},
        {"ok": 1},
        {"unexpected": True},
    ):
        replies = iter([status, {**message, **override}])
        current._control = lambda _, source=replies: next(source)
        assert current.dispatch(observe) == DENIED
    current._control = lambda _: {"ok": True, "request_ids": [request_id, str(uuid4())]}
    assert current.dispatch(observe) == DENIED


def native_probe_summary():
    return {
        "passed": True,
        "scope": "owned-L1-email-password-probe",
        "email_verified": True,
        "password_set_after_verification": True,
        "signup_password_login": True,
        "new_password_login": True,
        "old_password_rejected": True,
        "immutable_identity_preserved": True,
        "reset_replay_denied": True,
        "automatic_memberships": 0,
        "external_delivery_verified": False,
        "contact_change": "verified-contact-subset",
        "all_old_sessions": "verified-password-and-contact-subsets",
        "enrollment": "verified-owned-fixture",
        "credential_rollback": {
            **{
                key: True
                for key in (
                    "passed",
                    "native_policy_rejected",
                    "before_remove_rolled_back",
                    "after_remove_rolled_back",
                    "native_hook_deltas",
                    "stable_identity",
                    "unrelated_subject_valid",
                    "fault_disabled",
                )
            },
            "scope": "owned-L1-native-password-rollback-subset",
            "pending": [
                "CR-03",
                "CR-04-complete",
                "CR-06",
                "CR-07",
                "CR-08",
                "CR-10",
                "CR-12-complete",
            ],
        },
        "contact_revocation": {
            "passed": True,
            "scope": "owned-L1-contact-revocation-subset",
            "callback": "dropped",
            "native_submit_status": 200,
            "old_contact_notice": "verified_old_contact_notice",
            "memberships": 0,
            **{
                key: True
                for key in (
                    "fresh_native_reauthentication",
                    "captured_new_contact_action",
                    "pending_old_contact_unchanged",
                    "abandoned_form_unchanged",
                    "pending_new_contact_login_denied",
                    "pending_old_login_requires_confirmation",
                    "after_remove_contact_rolled_back",
                    "existing_membership_preserved",
                    "dormant_session_removed",
                    "concurrent_protected_request_checked",
                    "concurrent_old_sso_denied",
                    "tampered_action_denied",
                    "old_cookies_rejected",
                    "old_bearers_rejected",
                    "old_sso_rejected",
                    "initiating_sso_rejected",
                    "logout_unchecked",
                    "fresh_verified_new_contact",
                    "immutable_identity_preserved",
                    "old_contact_login_denied",
                    "stable_username_login",
                    "replay_denied",
                    "unrelated_subject_valid",
                )
            },
            "pending": [
                "CR-03-complete",
                "CR-04-complete",
                "CR-05",
                "CR-06",
                "CR-07",
                "CR-08",
                "CR-10",
                "CR-12-complete",
            ],
        },
        "credential_revocation": {
            "passed": True,
            "scope": "owned-L1-password-revocation-subset",
            "callback": "dropped",
            "native_reset_status": 200,
            "old_authority_leases": {
                **{
                    name: True
                    for name in (
                        "passed",
                        "prechange_lease_issued",
                        "prechange_bearer_valid",
                        "pending_native_code_held",
                        "old_bearers_rejected",
                        "unexpired_authority",
                        "concurrent_refresh_issued",
                    )
                },
                "scope": "owned-L1-old-refresh-and-pending-code-subset",
                "refresh_outcome": "invalid_grant",
                "pending_code_outcome": "issued_api_denied",
                "pending": ["CR-06-concurrent", "CR-07", "CR-08", "CR-10", "CR-12-complete"],
            },
            "offline_grant_denial": {
                **{
                    name: True
                    for name in (
                        "passed",
                        "offline_grant_denied",
                        "no_token_redemption",
                        "same_identity",
                        "scope_only_change",
                    )
                },
                "scope": "owned-L1-offline-grant-denial-subset",
                "denial": "invalid_scope_response",
                "pending": [
                    "CR-07-restart",
                    "CR-07-existing-offline-authority",
                    "CR-06",
                    "CR-08",
                    "CR-10",
                    "CR-12-complete",
                ],
            },
            **{
                key: True
                for key in (
                    "two_independent_sso",
                    "old_cookies_rejected",
                    "old_bearers_rejected",
                    "old_sso_rejected",
                    "initiating_cookie_rejected",
                    "logout_unchecked",
                    "unrelated_subject_valid",
                    "fresh_same_identity",
                    "old_password_rejected",
                    "reset_replay_denied",
                )
            },
            "pending": [
                "CR-03",
                "CR-04-complete",
                "CR-05",
                "CR-06",
                "CR-07",
                "CR-08",
                "CR-10",
                "CR-12-complete",
            ],
        },
    }


def test_native_probe_evidence_keeps_unimplemented_contracts_pending_and_minimized():
    value = native_probe_summary()
    assert IDENTITY.validated_email_lifecycle_summary(value) == value
    for changes in (
        {"all_old_sessions": "passed"},
        {"credential_revocation": {}},
        {"credential_rollback": {}},
        {"credential_rollback": {**value["credential_rollback"], "fault_disabled": False}},
        {"credential_rollback": {**value["credential_rollback"], "pending": []}},
        {"contact_revocation": {}},
        {"contact_revocation": {**value["contact_revocation"], "pending": []}},
        {"contact_revocation": {**value["contact_revocation"], "old_contact_notice": "delivered"}},
        {"credential_revocation": {**value["credential_revocation"], "pending": []}},
        {"contact_change": "passed"},
        {"enrollment": "passed"},
        {"external_delivery_verified": True},
        {"automatic_memberships": False},
        {"signup_password_login": 1},
        {"reset_replay_denied": False},
        {"action_url": "private-action"},
        {"old_password": "private-password"},
    ):
        with pytest.raises(IDENTITY.S.StackError) as caught:
            IDENTITY.validated_email_lifecycle_summary({**value, **changes})
        assert "private" not in str(caught.value)


def test_native_probe_mode_cannot_combine_with_other_capture_or_provider_mode(monkeypatch):
    # These guards execute before prerequisite checks, credential reads or Docker.
    monkeypatch.setattr(IDENTITY.S, "docker", lambda *_a, **_kw: pytest.fail("Unexpected Docker"))
    for arguments in (
        {"email_lifecycle": True, "capture_delivery": True},
        {"email_lifecycle": True, "hosted_run_dir": "private-provider"},
        {"email_lifecycle": "true"},
    ):
        with pytest.raises(IDENTITY.S.StackError):
            IDENTITY.main(**arguments)


def test_old_authority_subset_receipts_cannot_hide_expiry_unknown_or_private_fields():
    summary = native_probe_summary()["credential_revocation"]
    for field, validator in (
        ("old_authority_leases", IDENTITY.validated_lease_summary),
        ("offline_grant_denial", IDENTITY.validated_offline_summary),
    ):
        proof = summary[field]
        assert validator(proof) == proof
        for name, original in proof.items():
            for changed in (None, 1, "private-marker"):
                if original == changed and type(original) is type(changed):
                    continue
                with pytest.raises(IDENTITY.S.StackError) as denied:
                    validator({**proof, name: changed})
                assert "private-marker" not in str(denied.value)
        for changed in (
            {**proof, "pending": []},
            {**proof, "code": "private-marker"},
            {name: value for name, value in proof.items() if name != "scope"},
        ):
            with pytest.raises(IDENTITY.S.StackError):
                validator(changed)
