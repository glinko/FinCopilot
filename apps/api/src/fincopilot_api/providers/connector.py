"""Connector verification port; no callback payload is a provider receipt.

The local Mock source is a closed deterministic catalogue. Its SQL writer also
checks the same catalogue before staging IDs. No token or financial fact exists
here. A future external adapter needs its own reviewed verification/writer path.
"""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, repr=False)
class ConnectorReceipt:
    connection_id: str
    account_ids: tuple[str, ...]


class ConnectorPort(Protocol):
    async def verify(
        self, remote_uuid: UUID, profile_id: str, connection_id: str
    ) -> ConnectorReceipt | None: ...


class MockConnector:
    async def verify(
        self, remote_uuid: UUID, profile_id: str, connection_id: str
    ) -> ConnectorReceipt | None:
        if profile_id != "p_Mock" + remote_uuid.hex or connection_id != "mock-" + remote_uuid.hex:
            return None
        return ConnectorReceipt(connection_id, ("cash", "card"))
