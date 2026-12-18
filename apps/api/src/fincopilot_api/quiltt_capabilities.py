"""Offline comparison of Quiltt capability evidence. No reader or session authority.

Only a private collector can attest ownership, key introspection, schema and
current rights. Never accept these records from a browser. Equality cannot
establish that an assertion is true. Runtime grants and ADR-019 repair remain
separate. No external origin is inferred from the Dashboard product name.
"""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import ConfigDict, Field, ValidationError

from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.quiltt import VERSION, DataModel

# Owned Sandbox introspection on 2026-12-18. Connection, Account and Transaction
# expose ConnectionProvider. This mapping pins schema vocabulary only.
SCHEMA_SHA256 = "c9e8fa059d3c2328f7a3a272e46b8e74f86e956032e58cf4966e69f62d06dac1"
_SCHEMA_ORIGINS = {"mx": "MX", "finicity": "FINICITY"}

_Wire = Annotated[str, Field(pattern=r"^[A-Z][A-Z_0-9]{0,63}$")]
_ConnectionId = Annotated[str, Field(pattern=r"^conn_[A-Za-z0-9]{1,120}$")]


class _Evidence(DataModel):
    model_config = ConfigDict(strict=True, extra="forbid", revalidate_instances="always")


class _Pin(_Evidence):
    """Independent per-configuration pin, not a global set of interchangeable origins."""

    tenant_id: UUID
    configuration_id: UUID
    environment_id: Annotated[str, Field(pattern=r"^env_[A-Za-z0-9]{1,100}$")]
    connector_id: Annotated[str, Field(pattern=r"^[a-z0-9]{6,30}$")]
    upstream: Literal["mx", "finicity"]
    origin: _Wire
    schema_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class _Observation(_Evidence):
    pin: _Pin
    api_version: str
    mode: Literal["SANDBOX"]
    # A normalized request for this check, not a claim about every product
    # available in the environment. Enabling optional history grants no use.
    products: tuple[Literal["balances"], Literal["transactions"]]
    owned: bool
    current_rights: bool
    within_quota: bool
    no_charge_confirmed: bool
    mx_enrichment: bool


class _Account(_Evidence):
    id: Annotated[str, Field(pattern=r"^acct_[A-Za-z0-9]{1,120}$")]
    connection_id: _ConnectionId
    provider: _Wire


class _Connection(_Evidence):
    id: _ConnectionId
    provider: _Wire
    status: Literal["SYNCING", "SYNCED"]


class _Inventory(_Evidence):
    profile_id: Annotated[str, Field(pattern=r"^p_[A-Za-z0-9]{1,120}$")]
    attempt_id: UUID
    tenant_id: UUID
    configuration_id: UUID
    actor_id: UUID
    exclusive_owner: bool
    consent_current: bool
    complete: bool
    connections: Annotated[tuple[_Connection, ...], Field(max_length=1)]
    accounts: Annotated[tuple[_Account, ...], Field(max_length=100)]


def check_capability_evidence(
    *, approved: object, observed: object, before: object, after: object
) -> None:
    """Check one new connection's server-side evidence, never a repair or subset.

    Compare the entire inventory against the pre-launch empty Profile and its
    retained attempt binding. Reject unknown fields, including any request for
    paid backfill, refresh or extra processors. Return no reusable capability.
    """
    try:
        pin = _Pin.model_validate(approved)
        receipt = _Observation.model_validate(observed)
        initial = _Inventory.model_validate(before)
        final = _Inventory.model_validate(after)
    except ValidationError:
        # Do not preserve private validation details in exception chains.
        pass
    else:
        if (
            pin == receipt.pin
            and pin.schema_sha256 == SCHEMA_SHA256
            and pin.origin == _SCHEMA_ORIGINS.get(pin.upstream)
            and receipt.api_version == VERSION == "2026-04-01"
            and receipt.owned
            and receipt.current_rights
            and receipt.within_quota
            and receipt.no_charge_confirmed
            and not receipt.mx_enrichment
            and not initial.connections
            and not initial.accounts
            and initial.tenant_id == pin.tenant_id
            and initial.configuration_id == pin.configuration_id
            and initial.exclusive_owner
            and initial.consent_current
            and initial.complete
            and initial == final.model_copy(update={"accounts": (), "connections": ()})
            and final.connections
            and final.connections[0].provider == pin.origin
            and final.accounts
            and len({a.id for a in final.accounts}) == len(final.accounts)
            and all(
                a.connection_id == final.connections[0].id and a.provider == pin.origin
                for a in final.accounts
            )
        ):
            return
    raise ProviderError(ErrorCode.DENIED)
