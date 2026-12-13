"""ADR-030 Sandbox credential kernel; the caller owns locked SQL authority/state.

These immutable values and transitions are not a store, authorization issuer or
durable recovery journal. Persist each transition atomically with its denial and
current generations before performing more work. Never expose storage_payload()
or the explicit secret accessors through an application/export DTO.
"""

import base64
import hmac
import json
import os
import re
from collections.abc import Mapping
from typing import Literal, Self
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import BaseModel, ConfigDict, Field, SecretStr, StrictBool, model_validator

from fincopilot_api.providers.contracts import ErrorCode, ProviderError

Purpose = Literal["acquisition", "cleanup"]
CustodyState = Literal["active", "cleanup", "quarantined", "removed"]
ReadOperation = Literal["item_get", "accounts_get", "transactions_sync"]
Generation = int
_MAX_GENERATION = 2_147_483_647
_TOKEN = re.compile(r"access-sandbox-[A-Za-z0-9_-]{1,200}\Z")


def _deny() -> None:
    raise ProviderError(ErrorCode.DENIED)


class _PrivateModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(private_data=suppressed)"

    def __str__(self) -> str:
        return self.__repr__()


class PlaidItemBinding(_PrivateModel):
    """Internal server mapping, not a client-supplied grant or Quiltt Profile."""

    binding_id: UUID = Field(strict=True)
    tenant_id: UUID = Field(strict=True)
    owner_id: UUID = Field(strict=True)
    configuration_id: UUID = Field(strict=True)
    workspace_id: UUID = Field(strict=True)
    namespace_id: UUID = Field(strict=True)
    item_id: SecretStr = Field(exclude=True, repr=False)
    actor_generation: Generation = Field(strict=True, ge=1, le=_MAX_GENERATION)
    tenant_generation: Generation = Field(strict=True, ge=1, le=_MAX_GENERATION)
    configuration_generation: Generation = Field(strict=True, ge=1, le=_MAX_GENERATION)
    source_generation: Generation = Field(strict=True, ge=1, le=_MAX_GENERATION)
    credential_generation: Generation = Field(strict=True, ge=1, le=_MAX_GENERATION)
    account_ids: tuple[UUID, ...] = Field(strict=True, min_length=1, max_length=100)

    @model_validator(mode="after")
    def bounded(self) -> Self:
        item = self.item_id.get_secret_value()
        if (
            not 1 <= len(item) <= 128
            or any(ord(char) < 33 or ord(char) > 126 for char in item)
            or any(type(value) is not UUID for value in self.account_ids)
            or len(set(self.account_ids)) != len(self.account_ids)
        ):
            raise ValueError("Invalid private Item binding")
        return self


class CurrentCustodyProof(_PrivateModel):
    """Projection of current locked SQL checks; constructing this is not authority.

    source_generation must include the caller's current selected-account/consent
    lineage. consent_current is checked independently, never inferred from token
    possession, a matching contact, membership or administrative role.
    """

    binding: PlaidItemBinding
    revision: int = Field(strict=True, ge=1, le=_MAX_GENERATION)
    state: CustodyState
    tombstone: StrictBool
    source_authorized: StrictBool
    consent_current: StrictBool


class CleanupCustodyProof(_PrivateModel):
    """Separate locked cleanup authority; no financial acquisition permission."""

    binding: PlaidItemBinding
    revision: int = Field(strict=True, ge=1, le=_MAX_GENERATION)
    state: CustodyState
    tombstone: StrictBool
    cleanup_authorized: StrictBool


class _SealedToken(_PrivateModel):
    key_version: int = Field(strict=True, ge=1, le=_MAX_GENERATION)
    purpose: Purpose
    ciphertext: SecretStr = Field(exclude=True, repr=False)


class CustodyRecord(_PrivateModel):
    binding: PlaidItemBinding
    revision: int = Field(strict=True, ge=1, le=_MAX_GENERATION)
    state: CustodyState
    tombstone: StrictBool
    sealed: _SealedToken | None = Field(exclude=True, repr=False)

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if self.state == "removed":
            valid = self.tombstone and self.sealed is None
        elif self.state == "active":
            valid = not self.tombstone and self.sealed is not None
            valid = valid and self.sealed is not None and self.sealed.purpose == "acquisition"
        elif self.state == "cleanup":
            valid = self.tombstone and self.sealed is not None
            valid = valid and self.sealed is not None and self.sealed.purpose == "cleanup"
        else:
            valid = self.sealed is not None
        if not valid:
            raise ValueError("Invalid private custody state")
        return self

    def storage_payload(self) -> bytes | None:
        """Explicit backend-only ciphertext serialization, excluded from model_dump."""
        if self.sealed is None:
            return None
        return json.dumps(
            {
                "kind": "plaid-sandbox-item-v1",
                "key_version": self.sealed.key_version,
                "purpose": self.sealed.purpose,
                "ciphertext": self.sealed.ciphertext.get_secret_value(),
            },
            separators=(",", ":"),
        ).encode("ascii")


def _same(left: PlaidItemBinding, right: PlaidItemBinding) -> bool:
    return left == right


def _current(record: CustodyRecord, proof: CurrentCustodyProof) -> None:
    if (
        not proof.source_authorized
        or not proof.consent_current
        or record.revision != proof.revision
        or record.state != proof.state
        or record.tombstone != proof.tombstone
        or not _same(record.binding, proof.binding)
    ):
        _deny()


def _cleanup(record: CustodyRecord, proof: CleanupCustodyProof) -> None:
    if (
        not proof.cleanup_authorized
        or record.revision != proof.revision
        or record.state != proof.state
        or record.tombstone != proof.tombstone
        or not _same(record.binding, proof.binding)
    ):
        _deny()


def _next(value: int) -> int:
    if value >= _MAX_GENERATION:
        _deny()
    return value + 1


class PlaidItemVault:
    """Same AES-GCM primitive as SessionVault, separate keys/domain/purpose/AAD.

    Keys are caller-owned external custody, not generated or loaded from an env
    here. Their version must not be reused for a different key. This kernel does
    not promise memory zeroization, key independence discovery or remote removal.
    """

    def __init__(self, keys: Mapping[int, bytes], active_key_version: int):
        if (
            type(active_key_version) is not int
            or active_key_version not in keys
            or not 1 <= len(keys) <= 16
            or any(type(v) is not int or not 1 <= v <= _MAX_GENERATION for v in keys)
            or any(type(key) is not bytes or len(key) != 32 for key in keys.values())
            or len(set(keys.values())) != len(keys)
        ):
            _deny()
        self._keys = {version: AESGCM(key) for version, key in keys.items()}
        self._active = active_key_version

    def __repr__(self) -> str:
        return "PlaidItemVault(keys=suppressed)"

    @staticmethod
    def _aad(binding: PlaidItemBinding, purpose: Purpose, version: int) -> bytes:
        fields = binding.model_dump(mode="json")
        fields["item_id"] = binding.item_id.get_secret_value()
        return json.dumps(
            ["plaid-sandbox-item-v1", purpose, version, fields],
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

    def _seal(self, binding: PlaidItemBinding, token: SecretStr, purpose: Purpose) -> _SealedToken:
        value = token.get_secret_value()
        if _TOKEN.fullmatch(value) is None:
            _deny()
        nonce = os.urandom(12)
        payload = nonce + self._keys[self._active].encrypt(
            nonce, value.encode("ascii"), self._aad(binding, purpose, self._active)
        )
        return _SealedToken(
            key_version=self._active,
            purpose=purpose,
            ciphertext=SecretStr(base64.b64encode(payload).decode("ascii")),
        )

    def _open(self, record: CustodyRecord, purpose: Purpose) -> SecretStr:
        try:
            sealed = record.sealed
            if sealed is None or sealed.purpose != purpose:
                _deny()
            assert sealed is not None
            raw = base64.b64decode(sealed.ciphertext.get_secret_value(), validate=True)
            if not 29 <= len(raw) <= 512:
                _deny()
            value = (
                self._keys[sealed.key_version]
                .decrypt(raw[:12], raw[12:], self._aad(record.binding, purpose, sealed.key_version))
                .decode("ascii")
            )
            if _TOKEN.fullmatch(value) is None:
                _deny()
            return SecretStr(value)
        except Exception:
            raise ProviderError(ErrorCode.DENIED) from None

    def create(self, binding: PlaidItemBinding, token: SecretStr) -> CustodyRecord:
        """Caller must first verify the exact provider attempt/Item and SQL scope."""
        return CustodyRecord(
            binding=binding,
            revision=1,
            state="active",
            tombstone=False,
            sealed=self._seal(binding, token, "acquisition"),
        )

    def active_token(
        self, record: CustodyRecord, proof: CurrentCustodyProof, operation: ReadOperation
    ) -> SecretStr:
        _current(record, proof)
        if (
            record.state != "active"
            or record.tombstone
            or operation not in {"item_get", "accounts_get", "transactions_sync"}
        ):
            _deny()
        return self._open(record, "acquisition")

    def cleanup_token(
        self, record: CustodyRecord, proof: CleanupCustodyProof, operation: Literal["item_remove"]
    ) -> SecretStr:
        _cleanup(record, proof)
        if record.state != "cleanup" or not record.tombstone or operation != "item_remove":
            _deny()
        return self._open(record, "cleanup")

    def revoke(self, record: CustodyRecord, proof: CleanupCustodyProof) -> CustodyRecord:
        """Return a denial+cleanup transition; caller atomically persists tombstone."""
        _cleanup(record, proof)
        if record.state in {"removed", "cleanup"}:
            return record
        assert record.sealed is not None
        try:
            token = self._open(record, record.sealed.purpose)
            binding = record.binding.model_copy(
                update={"credential_generation": _next(record.binding.credential_generation)}
            )
            return CustodyRecord(
                binding=binding,
                revision=_next(record.revision),
                state="cleanup",
                tombstone=True,
                sealed=self._seal(binding, token, "cleanup"),
            )
        except ProviderError:
            # Key loss or exhausted counters cannot prevent immediate denial.
            # The escrow stays quarantined, not claimed removed or discarded.
            return self.quarantine(record, current_tombstone=True)

    def rotate(
        self,
        record: CustodyRecord,
        proof: CurrentCustodyProof,
        token: SecretStr,
        verified_item_id: SecretStr,
    ) -> CustodyRecord:
        old = self.active_token(record, proof, "item_get")
        if not hmac.compare_digest(
            verified_item_id.get_secret_value().encode("utf-8"),
            record.binding.item_id.get_secret_value().encode("utf-8"),
        ) or hmac.compare_digest(
            old.get_secret_value().encode("utf-8"), token.get_secret_value().encode("utf-8")
        ):
            _deny()
        binding = record.binding.model_copy(
            update={"credential_generation": _next(record.binding.credential_generation)}
        )
        return CustodyRecord(
            binding=binding,
            revision=_next(record.revision),
            state="active",
            tombstone=False,
            sealed=self._seal(binding, token, "acquisition"),
        )

    @staticmethod
    def quarantine(record: CustodyRecord, *, current_tombstone: bool) -> CustodyRecord:
        """Restore/uncertainty never restores active use or clears a tombstone.

        At the maximum revision, only terminal quarantine remains possible. Its
        distinct state/tombstone must be CAS-persisted and proof-checked by SQL;
        increment-requiring active recovery cannot run at that revision.
        """
        if type(current_tombstone) is not bool:
            _deny()
        if record.state == "removed":
            return record
        return CustodyRecord(
            binding=record.binding,
            revision=record.revision
            if record.revision == _MAX_GENERATION
            else _next(record.revision),
            state="quarantined",
            tombstone=record.tombstone or current_tombstone,
            sealed=record.sealed,
        )

    def recover_active(
        self,
        record: CustodyRecord,
        proof: CurrentCustodyProof,
        *,
        disposition: Literal["resume_authorized_read"],
    ) -> CustodyRecord:
        _current(record, proof)
        if (
            record.state != "quarantined"
            or record.tombstone
            or disposition != "resume_authorized_read"
        ):
            _deny()
        token = self._open(record, "acquisition")
        return CustodyRecord(
            binding=record.binding,
            revision=_next(record.revision),
            state="active",
            tombstone=False,
            sealed=self._seal(record.binding, token, "acquisition"),
        )

    @staticmethod
    def confirm_removed(
        record: CustodyRecord,
        proof: CleanupCustodyProof,
        *,
        verified_item_id: SecretStr,
        outcome: Literal["removed", "item_not_found"],
    ) -> CustodyRecord:
        _cleanup(record, proof)
        if (
            record.state not in {"cleanup", "removed"}
            or not record.tombstone
            or outcome not in {"removed", "item_not_found"}
            or not hmac.compare_digest(
                verified_item_id.get_secret_value().encode("utf-8"),
                record.binding.item_id.get_secret_value().encode("utf-8"),
            )
        ):
            _deny()
        if record.state == "removed":
            return record
        return CustodyRecord(
            binding=record.binding,
            revision=_next(record.revision),
            state="removed",
            tombstone=True,
            sealed=None,
        )


def record_from_storage(
    binding: PlaidItemBinding,
    *,
    revision: int,
    state: CustodyState,
    tombstone: bool,
    payload: bytes | None,
) -> CustodyRecord:
    """Load the locked row's envelope, never treat loading as authorization."""
    try:
        sealed = None
        if payload is not None:
            if type(payload) is not bytes or not 1 <= len(payload) <= 2048:
                _deny()
            pairs = json.loads(payload, object_pairs_hook=list)
            if not isinstance(pairs, list) or any(not isinstance(p, tuple) for p in pairs):
                _deny()
            data = dict(pairs)
            if (
                len(pairs) != len(data)
                or set(data) != {"kind", "key_version", "purpose", "ciphertext"}
                or data.pop("kind") != "plaid-sandbox-item-v1"
            ):
                _deny()
            sealed = _SealedToken.model_validate(data)
        return CustodyRecord(
            binding=binding, revision=revision, state=state, tombstone=tombstone, sealed=sealed
        )
    except Exception:
        raise ProviderError(ErrorCode.DENIED) from None
