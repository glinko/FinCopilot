"""Real AEAD and independent-head rollback/tamper negatives, no fixture secrets."""

import asyncio
import json
import os
import secrets
from pathlib import Path
from uuid import uuid4

import pytest
from fincopilot_api.privacy_storage import (
    ZERO,
    ArtifactCipher,
    ArtifactContext,
    JournalCodec,
    PrivacyControl,
    PrivacyUnavailable,
    SuppressionIntent,
    SuppressionJournal,
    canonical,
    load_control,
)
from pydantic import ValidationError


def intent(**patch):
    return SuppressionIntent.model_validate(
        dict(
            operation_id=uuid4(),
            tenant_id=uuid4(),
            actor_id=uuid4(),
            workspace_id=uuid4(),
            kind="delete",
            consent_id=None,
            **patch,
        )
    )


def artifact():
    return ArtifactContext(
        job_id=uuid4(),
        tenant_id=uuid4(),
        requester_id=uuid4(),
        scope_digest=secrets.token_hex(32),
        ordinal=0,
        expires_at=500,
    )


def test_real_encryption_is_bound_to_actor_tenant_scope_chunk_and_expiry():
    context = artifact()
    cipher = ArtifactCipher(secrets.token_hex(32), 1024)
    payload = b'{"amount_minor":"-9007199254740993","currency":"USD"}'
    encrypted = cipher.seal(payload, context)
    assert payload not in encrypted
    assert cipher.open(encrypted, context, now=499) == payload
    for patch in (
        {"job_id": uuid4()},
        {"tenant_id": uuid4()},
        {"requester_id": uuid4()},
        {"scope_digest": secrets.token_hex(32)},
        {"ordinal": 1},
        {"expires_at": 501},
    ):
        with pytest.raises(PrivacyUnavailable):
            cipher.open(encrypted, context.model_copy(update=patch), now=499)
    for now in (500, 501, True):
        with pytest.raises(PrivacyUnavailable):
            cipher.open(encrypted, context, now=now)


def test_encrypted_bytes_tamper_or_bounds_never_return_partial_plaintext():
    cipher = ArtifactCipher(secrets.token_hex(32), 1024)
    context = artifact()
    encrypted = cipher.seal(b"synthetic-private-record", context)
    for damaged in (encrypted[:-1], encrypted + b"x", bytes([encrypted[0] ^ 1]) + encrypted[1:]):
        with pytest.raises(PrivacyUnavailable) as error:
            cipher.open(damaged, context, now=1)
        assert "synthetic-private" not in str(error.value)
    for payload in (b"", b"x" * 1025):
        with pytest.raises(PrivacyUnavailable):
            cipher.seal(payload, context)


def chain():
    codec = JournalCodec(secrets.token_hex(32))
    first = codec.entry(intent(), codec.head(0, ZERO))
    second = codec.entry(intent(), codec.head(first.seq, first.mac))
    raw = b"".join(canonical(row.model_dump(mode="json")) + b"\n" for row in (first, second))
    return codec, first, second, raw, codec.head(second.seq, second.mac)


def test_newer_independent_head_rejects_an_authentic_older_financial_authority():
    codec, first, second, raw, head = chain()
    assert codec.verify(raw, head) == [first, second]
    older = canonical(first.model_dump(mode="json")) + b"\n"
    # The first entry is genuinely signed. The latest external head still rejects rollback.
    with pytest.raises(PrivacyUnavailable):
        codec.verify(older, head)
    with pytest.raises(PrivacyUnavailable):
        codec.verify(b"", head)


def test_journal_tamper_reorder_duplicate_or_partial_tail_fail_closed():
    codec, first, second, raw, head = chain()
    lines = raw.splitlines(keepends=True)
    changed = json.loads(lines[0])
    changed["workspace_id"] = str(uuid4())
    for damaged in (
        raw[:-1],
        lines[1] + lines[0],
        lines[0] + raw,
        canonical(changed) + b"\n" + lines[1],
    ):
        with pytest.raises(PrivacyUnavailable):
            codec.verify(damaged, head)
    with pytest.raises(PrivacyUnavailable):
        codec.verify(raw, head.model_copy(update={"seq": 1}))


def test_journal_accepts_only_minimum_closed_opaque_authority_fields():
    value = intent().model_dump()
    for key in ("amount_minor", "merchant", "provider_token", "user_email", "raw_payload"):
        with pytest.raises(ValidationError):
            SuppressionIntent.model_validate({**value, key: "private"})
    with pytest.raises(ValidationError):
        SuppressionIntent.model_validate({**value, "kind": "revoke", "consent_id": None})
    with pytest.raises(ValidationError):
        SuppressionIntent.model_validate({**value, "kind": "delete", "consent_id": uuid4()})


def control(tmp_path: Path):
    journal = tmp_path / "journal"
    head = tmp_path / "operator-head"
    journal.mkdir(mode=0o700)
    head.mkdir(mode=0o700)
    return PrivacyControl(
        instance_id=secrets.token_hex(16),
        artifact_key=secrets.token_hex(32),
        journal_key=secrets.token_hex(32),
        journal_path=journal / "intents.jsonl",
        head_path=head / "trusted.json",
        proof_seconds=15,
        artifact_seconds=60,
        chunk_bytes=1024,
        max_artifact_bytes=2048,
    )


@pytest.mark.skipif(
    not hasattr(os, "O_NOFOLLOW"),
    reason="Private file boundary requires native no-follow semantics",
)
def test_real_private_journal_requires_explicit_bootstrap_and_separate_authority(tmp_path):
    config = control(tmp_path)
    journal = SuppressionJournal(config)
    with pytest.raises(PrivacyUnavailable):
        journal.verified()
    journal.initialize_for_operator()
    assert journal.verified()[1].seq == 0
    value = intent()
    first = journal.append(value)
    assert first.seq == 1 and journal.append(value) == first
    assert len(journal.verified()[0]) == 1
    with pytest.raises(PrivacyUnavailable):
        journal.append(value.model_copy(update={"workspace_id": uuid4()}))
    latest_head = config.head_path.read_bytes()
    config.journal_path.write_bytes(b"")
    assert config.head_path.read_bytes() == latest_head
    with pytest.raises(PrivacyUnavailable):
        journal.verified()


@pytest.mark.skipif(
    not hasattr(os, "O_NOFOLLOW"),
    reason="Private file boundary requires native no-follow semantics",
)
def test_control_rejects_permissive_secret_file_symlink_and_bff_key_reuse(tmp_path):
    config = control(tmp_path)
    path = tmp_path / "privacy-control.private.json"
    data = config.model_dump(mode="json")
    data["artifact_key"] = config.artifact_key.get_secret_value()
    data["journal_key"] = config.journal_key.get_secret_value()
    path.write_bytes(canonical(data))
    path.chmod(0o600)
    assert load_control(path).proof_seconds == 15
    with pytest.raises(PrivacyUnavailable):
        load_control(path, forbidden_keys=(config.artifact_key.get_secret_value(),))
    path.chmod(0o644)
    with pytest.raises(PrivacyUnavailable):
        load_control(path)
    path.chmod(0o600)
    link = tmp_path / "linked.private.json"
    link.symlink_to(path)
    with pytest.raises(PrivacyUnavailable):
        load_control(link)


def try_private_lock(journal):
    try:
        with journal.lock():
            return True
    except PrivacyUnavailable:
        return False


@pytest.mark.skipif(
    not hasattr(os, "O_NOFOLLOW"),
    reason="Private file boundary requires native no-follow semantics",
)
async def test_same_task_nested_journal_leases_hold_physical_lock_until_last_release(tmp_path):
    journal = SuppressionJournal(control(tmp_path))
    journal.initialize_for_operator()
    outer, inner = journal.lock(), journal.lock()
    outer.__enter__()
    inner.__enter__()
    try:
        assert journal.verified_locked()[1].seq == 0
        outer.__exit__(None, None, None)
        # Non-LIFO release models the async transaction and pool lease lifetimes.
        # Another OS thread inherits context through to_thread, but cannot borrow.
        assert await asyncio.to_thread(try_private_lock, journal) is False
    finally:
        inner.__exit__(None, None, None)
    assert await asyncio.to_thread(try_private_lock, journal) is True


@pytest.mark.skipif(
    not hasattr(os, "O_NOFOLLOW"),
    reason="Private file boundary requires native no-follow semantics",
)
async def test_child_task_inherits_context_but_cannot_borrow_active_parent_lease(tmp_path):
    journal = SuppressionJournal(control(tmp_path))
    journal.initialize_for_operator()

    async def child():
        return try_private_lock(journal)

    with journal.lock():
        assert await asyncio.create_task(child()) is False
        with journal.lock():
            assert journal.verified_locked()[1].seq == 0
    assert await asyncio.create_task(child()) is True


@pytest.mark.skipif(
    not hasattr(os, "O_NOFOLLOW"),
    reason="Private file boundary requires native no-follow semantics",
)
async def test_inactive_inherited_reference_does_not_extend_or_revive_parent_authority(tmp_path):
    journal = SuppressionJournal(control(tmp_path))
    journal.initialize_for_operator()
    gate = asyncio.Event()

    async def child():
        await gate.wait()
        return try_private_lock(journal)

    with journal.lock():
        pending = asyncio.create_task(child())
    gate.set()
    assert await pending is True


@pytest.mark.skipif(
    not hasattr(os, "O_NOFOLLOW"),
    reason="Private file boundary requires native no-follow semantics",
)
async def test_reentrant_lease_rejects_key_or_scope_rotation_under_same_task(tmp_path):
    config = control(tmp_path)
    journal = SuppressionJournal(config)
    journal.initialize_for_operator()
    with journal.lock():
        for patch in (
            {"artifact_key": secrets.token_hex(32)},
            {"journal_key": secrets.token_hex(32)},
            {"instance_id": secrets.token_hex(16)},
        ):
            rotated = PrivacyControl.model_validate({**config.model_dump(), **patch})
            with pytest.raises(PrivacyUnavailable):
                with SuppressionJournal(rotated).lock():
                    pytest.fail("Rotated authority borrowed an existing lease")
        assert await asyncio.to_thread(try_private_lock, journal) is False
    assert await asyncio.to_thread(try_private_lock, journal) is True


@pytest.mark.skipif(
    not hasattr(os, "O_NOFOLLOW"),
    reason="Private file boundary requires native no-follow semantics",
)
async def test_async_waiter_acquires_after_other_task_releases_without_borrowing(tmp_path):
    journal = SuppressionJournal(control(tmp_path))
    journal.initialize_for_operator()
    entered = asyncio.Event()

    async def waiter():
        async with journal.async_lock():
            entered.set()
            assert journal.verified_locked()[1].seq == 0

    with journal.lock():
        task = asyncio.create_task(waiter())
        await asyncio.sleep(0.02)
        assert not entered.is_set()
    await asyncio.wait_for(task, 0.8)
    assert entered.is_set()


@pytest.mark.skipif(
    not hasattr(os, "O_NOFOLLOW"),
    reason="Private file boundary requires native no-follow semantics",
)
async def test_async_waiter_times_out_and_cancelled_wait_does_not_leak_physical_lock(tmp_path):
    journal = SuppressionJournal(control(tmp_path))
    journal.initialize_for_operator()
    with journal.lock():
        task = asyncio.create_task(journal.acquire_async())
        with pytest.raises(PrivacyUnavailable):
            await asyncio.wait_for(task, 0.8)
        cancelled = asyncio.create_task(journal.acquire_async())
        await asyncio.sleep(0.01)
        cancelled.cancel()
        with pytest.raises(asyncio.CancelledError):
            await cancelled
        assert await asyncio.to_thread(try_private_lock, journal) is False
    async with journal.async_lock():
        assert journal.verified_locked()[1].seq == 0
    assert await asyncio.to_thread(try_private_lock, journal) is True


@pytest.mark.parametrize("budget", [0, -1, 5.01, True, "2", float("nan"), float("inf")])
async def test_async_authority_wait_rejects_invalid_or_unbounded_budget(tmp_path, budget):
    journal = SuppressionJournal(control(tmp_path))
    with pytest.raises(PrivacyUnavailable):
        await journal.acquire_async(budget)


@pytest.mark.skipif(
    not hasattr(os, "O_NOFOLLOW"),
    reason="Private file boundary requires native no-follow semantics",
)
async def test_async_waiter_can_use_existing_api_readiness_budget(tmp_path):
    journal = SuppressionJournal(control(tmp_path))
    journal.initialize_for_operator()
    entered = asyncio.Event()

    async def waiter():
        async with journal.async_lock(2.0):
            entered.set()

    with journal.lock():
        pending = asyncio.create_task(waiter())
        await asyncio.sleep(0.4)
        assert not entered.is_set()
    await asyncio.wait_for(pending, 1.5)
    assert entered.is_set()
