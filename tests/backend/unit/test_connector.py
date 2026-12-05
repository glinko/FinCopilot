"""Closed provider verification and secret-safe API validation."""

from uuid import uuid4

import pytest
from fincopilot_api.connectors import Start
from fincopilot_api.providers.connector import MockConnector
from pydantic import ValidationError


async def test_mock_receipt_requires_expected_profile_and_connection():
    remote = uuid4()
    port = MockConnector()
    result = await port.verify(remote, "p_Mock" + remote.hex, "mock-" + remote.hex)
    assert result is not None and result.account_ids == ("cash", "card")
    assert "cash" not in repr(result)
    assert await port.verify(remote, "p_Mock" + uuid4().hex, "mock-" + remote.hex) is None
    assert await port.verify(remote, "p_Mock" + remote.hex, "mock-" + uuid4().hex) is None


def test_connector_intent_is_strict_and_diagnostics_do_not_expose_proofs():
    body = dict(
        workspace_id=uuid4(),
        request_id=uuid4(),
        nonce="e" * 64,
        confirmed=True,
        consent_version="phase0-synthetic-v1",
    )
    value = Start(**body)
    assert value.nonce not in repr(value) and value.nonce not in str(value)
    for change in ({"confirmed": "true"}, {"nonce": "bearer-canary"}, {"token": "secret-canary"}):
        with pytest.raises(ValidationError) as error:
            Start(**{**body, **change})
        assert "bearer-canary" not in str(error.value) and "secret-canary" not in str(error.value)
