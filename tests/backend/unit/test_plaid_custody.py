"""Sandbox custody kernel tests; no external calls, durable store or SQL proof."""

import json
from uuid import uuid4

import pytest
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.plaid_custody import (
    CleanupCustodyProof,
    CurrentCustodyProof,
    CustodyRecord,
    PlaidItemBinding,
    PlaidItemVault,
    record_from_storage,
)
from pydantic import SecretStr, ValidationError

TOKEN = SecretStr("access-sandbox-private_canary_one")
SECOND = SecretStr("access-sandbox-private_canary_two")


def binding(**updates):
    fields = {
        **{
            name: uuid4()
            for name in (
                "binding_id",
                "tenant_id",
                "owner_id",
                "configuration_id",
                "workspace_id",
                "namespace_id",
            )
        },
        **{
            name: 1
            for name in (
                "actor_generation",
                "tenant_generation",
                "configuration_generation",
                "source_generation",
                "credential_generation",
            )
        },
        "item_id": SecretStr("synthetic-item-private-canary"),
        "account_ids": (uuid4(), uuid4()),
    }
    return PlaidItemBinding(**(fields | updates))


def current(record, **updates):
    return CurrentCustodyProof(
        **(
            {
                "binding": record.binding,
                "revision": record.revision,
                "state": record.state,
                "tombstone": record.tombstone,
                "source_authorized": True,
                "consent_current": True,
            }
            | updates
        )
    )


def cleanup(record, **updates):
    return CleanupCustodyProof(
        **(
            {
                "binding": record.binding,
                "revision": record.revision,
                "state": record.state,
                "tombstone": record.tombstone,
                "cleanup_authorized": True,
            }
            | updates
        )
    )


@pytest.fixture
def vault():
    return PlaidItemVault({1: b"a" * 32}, 1)


@pytest.fixture
def record(vault):
    return vault.create(binding(), TOKEN)


def denied(call):
    with pytest.raises(ProviderError) as error:
        call()
    assert error.value.code == ErrorCode.DENIED
    assert TOKEN.get_secret_value() not in str(error.value)


def test_private_repr_export_and_explicit_server_storage(vault, record):
    for value in (record, record.binding, current(record), cleanup(record), vault):
        assert TOKEN.get_secret_value() not in repr(value) + str(value)
        assert record.binding.item_id.get_secret_value() not in repr(value) + str(value)
    exported = record.model_dump_json()
    assert TOKEN.get_secret_value() not in exported
    assert "ciphertext" not in exported and "item_id" not in exported
    assert "sealed" not in exported
    payload = record.storage_payload()
    assert isinstance(payload, bytes) and TOKEN.get_secret_value().encode() not in payload
    restored = record_from_storage(
        record.binding,
        revision=record.revision,
        state=record.state,
        tombstone=record.tombstone,
        payload=payload,
    )
    assert vault.active_token(restored, current(restored), "transactions_sync") == TOKEN
    assert vault.create(record.binding, TOKEN).storage_payload() != payload


@pytest.mark.parametrize(
    "name",
    [
        "binding_id",
        "tenant_id",
        "owner_id",
        "configuration_id",
        "workspace_id",
        "namespace_id",
        "actor_generation",
        "tenant_generation",
        "configuration_generation",
        "source_generation",
        "credential_generation",
        "account_ids",
        "item_id",
    ],
)
def test_each_aad_binding_axis_refuses_ciphertext_substitution(vault, record, name):
    old = getattr(record.binding, name)
    replacement = (
        uuid4()
        if type(old).__name__ == "UUID"
        else old + 1
        if type(old) is int
        else (uuid4(),)
        if name == "account_ids"
        else SecretStr("other-item")
    )
    changed = record.model_copy(
        update={"binding": record.binding.model_copy(update={name: replacement})}
    )
    denied(lambda: vault.active_token(changed, current(changed), "accounts_get"))


@pytest.mark.parametrize("operation", ["item_get", "accounts_get", "transactions_sync"])
def test_only_current_authorized_consented_active_read_is_released(vault, record, operation):
    assert vault.active_token(record, current(record), operation) == TOKEN
    for proof in (
        current(record, source_authorized=False),
        current(record, consent_current=False),
        current(record, revision=2),
        current(record, binding=binding()),
    ):
        denied(lambda: vault.active_token(record, proof, operation))


@pytest.mark.parametrize(
    "operation",
    ["auth_get", "balance_refresh", "item_remove", "item_create", "enrich", "production"],
)
def test_unapproved_operations_are_never_read_authority(vault, record, operation):
    denied(lambda: vault.active_token(record, current(record), operation))


def test_key_kind_version_ciphertext_and_purpose_swaps_fail(vault, record):
    denied(
        lambda: PlaidItemVault({1: b"b" * 32}, 1).active_token(record, current(record), "item_get")
    )
    payload = json.loads(record.storage_payload())
    for updates in (
        {"kind": "quiltt-connector-v1"},
        {"key_version": 2},
        {"purpose": "cleanup"},
        {"ciphertext": "A" * 80},
    ):

        def attack():
            changed = record_from_storage(
                record.binding,
                revision=record.revision,
                state=record.state,
                tombstone=record.tombstone,
                payload=json.dumps(payload | updates).encode(),
            )
            vault.active_token(changed, current(changed), "item_get")

        denied(attack)
    changed = record.model_copy(
        update={"sealed": record.sealed.model_copy(update={"key_version": 2})}
    )
    denied(lambda: vault.active_token(changed, current(changed), "item_get"))


def test_revocation_immediately_denies_read_and_only_allows_current_cleanup(vault, record):
    revoked = vault.revoke(record, cleanup(record))
    assert revoked.state == "cleanup" and revoked.tombstone is True
    assert revoked.revision == 2 and revoked.binding.credential_generation == 2
    assert vault.revoke(revoked, cleanup(revoked)) == revoked
    denied(lambda: vault.active_token(revoked, current(revoked), "transactions_sync"))
    denied(lambda: vault.active_token(revoked, current(record), "accounts_get"))
    assert vault.cleanup_token(revoked, cleanup(revoked), "item_remove") == TOKEN
    denied(lambda: vault.cleanup_token(revoked, cleanup(record), "item_remove"))
    denied(
        lambda: vault.cleanup_token(
            revoked, cleanup(revoked, cleanup_authorized=False), "item_remove"
        )
    )
    denied(lambda: vault.cleanup_token(revoked, cleanup(revoked), "accounts_get"))
    denied(lambda: vault.cleanup_token(record, cleanup(record), "item_remove"))
    # Even swapping both row state and purpose cannot turn cleanup ciphertext into a read.
    forged = revoked.model_copy(
        update={
            "state": "active",
            "tombstone": False,
            "sealed": revoked.sealed.model_copy(update={"purpose": "acquisition"}),
        }
    )
    denied(lambda: vault.active_token(forged, current(forged), "item_get"))


def test_missing_key_still_returns_local_tombstone_without_claiming_removal(record):
    wrong = PlaidItemVault({2: b"b" * 32}, 2)
    revoked = wrong.revoke(record, cleanup(record))
    assert revoked.state == "quarantined" and revoked.tombstone is True
    assert revoked.storage_payload() == record.storage_payload()
    denied(lambda: wrong.active_token(revoked, current(revoked), "accounts_get"))
    denied(lambda: wrong.cleanup_token(revoked, cleanup(revoked), "item_remove"))
    original = PlaidItemVault({1: b"a" * 32}, 1)
    recovered_cleanup = original.revoke(revoked, cleanup(revoked))
    assert (
        original.cleanup_token(recovered_cleanup, cleanup(recovered_cleanup), "item_remove")
        == TOKEN
    )


@pytest.mark.parametrize("outcome", ["removed", "item_not_found"])
def test_only_exact_verified_item_removal_discards_escrow(vault, record, outcome):
    revoked = vault.revoke(record, cleanup(record))
    removed = vault.confirm_removed(
        revoked, cleanup(revoked), verified_item_id=record.binding.item_id, outcome=outcome
    )
    assert removed.state == "removed" and removed.tombstone
    assert removed.sealed is None and removed.storage_payload() is None
    assert (
        vault.confirm_removed(
            removed, cleanup(removed), verified_item_id=record.binding.item_id, outcome=outcome
        )
        == removed
    )
    assert vault.quarantine(removed, current_tombstone=False) == removed
    denied(lambda: vault.active_token(removed, current(removed), "accounts_get"))
    denied(lambda: vault.cleanup_token(removed, cleanup(removed), "item_remove"))
    for bad in ("timeout", "expired", "invalid_token", "unknown", "not_found"):
        denied(
            lambda: vault.confirm_removed(
                revoked, cleanup(revoked), verified_item_id=record.binding.item_id, outcome=bad
            )
        )
    denied(
        lambda: vault.confirm_removed(
            revoked, cleanup(revoked), verified_item_id=SecretStr("foreign-item"), outcome="removed"
        )
    )
    denied(
        lambda: vault.confirm_removed(
            record, cleanup(record), verified_item_id=record.binding.item_id, outcome="removed"
        )
    )


def test_rotation_preserves_item_scope_changes_generation_and_requires_verified_receipt(
    vault, record
):
    rotated = vault.rotate(record, current(record), SECOND, record.binding.item_id)
    assert rotated.state == "active" and not rotated.tombstone
    assert rotated.binding.item_id == record.binding.item_id
    assert rotated.binding.credential_generation == 2 and rotated.revision == 2
    assert rotated.binding.account_ids == record.binding.account_ids
    assert vault.active_token(rotated, current(rotated), "transactions_sync") == SECOND
    denied(lambda: vault.active_token(rotated, current(record), "transactions_sync"))
    denied(lambda: vault.rotate(record, current(record), SECOND, SecretStr("foreign-item")))
    denied(
        lambda: vault.rotate(
            record, current(record), SECOND, SecretStr("foreign-\u043a\u043b\u044e\u0447")
        )
    )
    denied(
        lambda: vault.rotate(
            record,
            current(record),
            SecretStr("access-sandbox-\u0442\u043e\u043a\u0435\u043d"),
            record.binding.item_id,
        )
    )
    denied(lambda: vault.rotate(record, current(record), TOKEN, record.binding.item_id))
    denied(
        lambda: vault.rotate(
            record, current(record, consent_current=False), SECOND, record.binding.item_id
        )
    )


def test_restore_and_unknown_outcomes_are_quarantined_until_explicit_current_disposition(
    vault, record
):
    restored = vault.quarantine(record, current_tombstone=False)
    assert restored.state == "quarantined" and not restored.tombstone
    denied(lambda: vault.active_token(restored, current(restored), "item_get"))
    denied(
        lambda: vault.recover_active(
            restored, current(record), disposition="resume_authorized_read"
        )
    )
    denied(lambda: vault.recover_active(restored, current(restored), disposition="automatic"))
    resumed = vault.recover_active(
        restored, current(restored), disposition="resume_authorized_read"
    )
    assert resumed.revision == 3
    assert vault.active_token(resumed, current(resumed), "item_get") == TOKEN
    erased = vault.quarantine(record, current_tombstone=True)
    erased_again = vault.quarantine(erased, current_tombstone=False)
    assert erased_again.tombstone is True
    denied(
        lambda: vault.recover_active(
            erased_again, current(erased_again), disposition="resume_authorized_read"
        )
    )
    denied(lambda: vault.rotate(erased, current(erased), SECOND, record.binding.item_id))


def test_locked_proof_pins_state_and_tombstone_against_quarantine_retag(vault, record):
    quarantined = vault.quarantine(record, current_tombstone=False)
    proof = current(quarantined)
    retagged = quarantined.model_copy(update={"state": "active"})
    denied(lambda: vault.active_token(retagged, proof, "accounts_get"))
    loaded = record_from_storage(
        quarantined.binding,
        revision=quarantined.revision,
        state="active",
        tombstone=False,
        payload=quarantined.storage_payload(),
    )
    denied(lambda: vault.active_token(loaded, proof, "transactions_sync"))
    denied(lambda: vault.active_token(record, current(record, tombstone=True), "item_get"))
    denied(lambda: vault.active_token(record, current(record, state="quarantined"), "item_get"))
    revoked = vault.revoke(record, cleanup(record))
    denied(lambda: vault.cleanup_token(revoked, cleanup(revoked, tombstone=False), "item_remove"))
    denied(
        lambda: vault.cleanup_token(revoked, cleanup(revoked, state="quarantined"), "item_remove")
    )


@pytest.mark.parametrize("exhaustion", ["credential", "revision", "both", "key_and_revision"])
def test_exhausted_counter_or_key_never_prevents_tombstoned_denial(vault, exhaustion):
    maximum = 2_147_483_647
    source = vault.create(
        binding(credential_generation=maximum if exhaustion in {"credential", "both"} else 1), TOKEN
    )
    if exhaustion in {"revision", "both", "key_and_revision"}:
        source = source.model_copy(update={"revision": maximum})
    used = PlaidItemVault({2: b"b" * 32}, 2) if exhaustion == "key_and_revision" else vault
    revoked = used.revoke(source, cleanup(source))
    assert revoked.state == "quarantined" and revoked.tombstone is True
    assert revoked.storage_payload() == source.storage_payload()
    assert revoked.revision == (maximum if source.revision == maximum else source.revision + 1)
    assert revoked.binding.credential_generation == source.binding.credential_generation
    denied(lambda: vault.active_token(revoked, current(source), "accounts_get"))
    denied(lambda: vault.active_token(revoked, current(revoked), "accounts_get"))
    denied(
        lambda: vault.recover_active(
            revoked, current(revoked), disposition="resume_authorized_read"
        )
    )
    denied(lambda: vault.cleanup_token(revoked, cleanup(revoked), "item_remove"))
    # Repeated denial cannot clear the tombstone or discard the unresolved escrow.
    again = used.quarantine(revoked, current_tombstone=False)
    assert again.tombstone is True and again.storage_payload() == source.storage_payload()


@pytest.mark.parametrize(
    "payload", [b"[]", b"{}", b"null", b"not-json", b"x" * 2049, b'{"kind":"x","kind":"x"}']
)
def test_malformed_private_storage_fails_closed(record, payload):
    denied(
        lambda: record_from_storage(
            record.binding, revision=1, state="active", tombstone=False, payload=payload
        )
    )


def test_fixed_sandbox_tokens_keys_and_metadata_bounds(vault, record):
    for token in (
        "access-production-canary",
        "",
        "access-sandbox-x\n",
        "access-sandbox-" + "x" * 201,
    ):
        denied(lambda: vault.create(record.binding, SecretStr(token)))
    for keys, version in (
        ({}, 1),
        ({True: b"a" * 32}, True),
        ({1: b"a"}, 1),
        ({1: b"a" * 32}, 2),
        ({1: b"a" * 32, 2: b"a" * 32}, 1),
    ):
        denied(lambda: PlaidItemVault(keys, version))
    for updates in (
        {"account_ids": ()},
        {"account_ids": tuple(uuid4() for _ in range(101))},
        {"account_ids": (record.binding.account_ids[0],) * 2},
        {"actor_generation": True},
        {"source_generation": 0},
        {"item_id": SecretStr("private\nvalue")},
    ):
        with pytest.raises(ValidationError):
            binding(**updates)
    with pytest.raises(ValidationError):
        CustodyRecord(
            binding=record.binding, revision=1, state="active", tombstone=True, sealed=record.sealed
        )
    with pytest.raises(ValidationError):
        CurrentCustodyProof(
            binding=record.binding, revision=1, source_authorized=1, consent_current=True
        )
    with pytest.raises(ValidationError):
        record.binding.source_generation = 2
