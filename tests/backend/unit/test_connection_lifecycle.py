import pytest
from fincopilot_api.connection_lifecycle import connectivity


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("INITIALIZING", "initializing"),
        ("SYNCING", "syncing"),
        ("SYNCED", "active"),
        ("ERROR_REPAIRABLE", "needs_repair"),
        ("ERROR_INSTITUTION", "degraded"),
        ("ERROR_PROVIDER", "degraded"),
        ("ERROR_SERVICE", "degraded"),
        ("DISCONNECTING", "disconnecting"),
        ("DISCONNECTED", "disconnected"),
        ("CONNECTED", "unknown"),
        ("FUTURE_STATUS", "unknown"),
        ("synced", "unknown"),
    ],
)
def test_verified_schema_statuses_and_extensible_unknowns(raw, expected):
    assert connectivity(raw) == expected
