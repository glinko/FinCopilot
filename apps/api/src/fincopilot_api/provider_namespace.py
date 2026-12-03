"""Explicit synthetic provider identity; metadata never grants financial access."""
from dataclasses import dataclass
from typing import Any, Literal
from uuid import UUID

from pydantic import Field

from fincopilot_api.contracts import ApiModel


class NamespaceMapping(ApiModel):
    connection_id: UUID
    tenant_id: UUID
    namespace_id: UUID
    provider: Literal["mock"]
    environment: Literal["synthetic"]
    configuration_ref: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,62}$", max_length=63)


@dataclass(frozen=True)
class NamespaceIdentity:
    tenant_id: UUID
    namespace_id: UUID
    provider: Literal["mock"]
    environment: Literal["synthetic"]
    configuration_ref: str


def verified_legacy_namespaces(
    supplied: Any, connection_tenants: dict[UUID, UUID],
) -> dict[UUID, NamespaceIdentity]:
    """Validate a complete operator-reviewed map; never infer an upstream profile.

    The caller supplies authoritative tenant roots from the locked workspace
    lineage, not request headers. This pure validator does not enroll identities,
    create permissions, read secrets, or mutate any financial source record.
    """
    if not isinstance(supplied, list) or len(supplied) != len(connection_tenants):
        raise ValueError("Complete reviewed provider namespace mapping required")
    result: dict[UUID, NamespaceIdentity] = {}
    identities: dict[UUID, NamespaceIdentity] = {}
    configurations: dict[tuple[UUID, str, str, str], UUID] = {}
    for raw in supplied:
        try:
            row = NamespaceMapping.model_validate(raw)
        except ValueError:
            raise ValueError("Invalid reviewed provider namespace mapping") from None
        if row.connection_id in result or connection_tenants.get(row.connection_id) != row.tenant_id:
            raise ValueError("Provider namespace mapping conflicts with source lineage")
        identity = NamespaceIdentity(row.tenant_id, row.namespace_id, row.provider,
                                     row.environment, row.configuration_ref)
        if row.namespace_id in identities and identities[row.namespace_id] != identity:
            raise ValueError("Provider namespace identity conflict")
        key = (row.tenant_id, row.provider, row.environment, row.configuration_ref)
        if key in configurations and configurations[key] != row.namespace_id:
            raise ValueError("Provider configuration identity conflict")
        identities[row.namespace_id] = identity
        configurations[key] = row.namespace_id
        result[row.connection_id] = identity
    if result.keys() != connection_tenants.keys():
        raise ValueError("Complete reviewed provider namespace mapping required")
    return result
