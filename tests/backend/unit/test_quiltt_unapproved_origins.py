"""P2-28. Candidate labels are adversarial inputs, never proof of wire values."""

from copy import deepcopy
from uuid import uuid4

import pytest
from fincopilot_api.providers import sync_runtime
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.quiltt import ProfileReceipt, QuilttClient, QuilttFailure
from fincopilot_api.worker.store import TerminalFailure
from pydantic import ValidationError
from test_profile_client import KEY, client, environment, reply
from test_quiltt_client import config, origin_client, origin_payload, origin_read
from test_quiltt_origin_runtime import reader_factory, registry, selected


@pytest.mark.parametrize("candidate", ["MX", "FINICITY", "Finicity"])
def test_unapproved_origin_cannot_be_injected_into_protected_client(candidate):
    forged = config().model_copy(update={"expected_connectivity_origin": candidate})
    with pytest.raises(ValidationError):
        QuilttClient(forged)


@pytest.mark.parametrize("candidate", ["MX", "FINICITY"])
@pytest.mark.parametrize("kind", ["bank", "balance", "enrichment"])
async def test_unapproved_claim_cannot_start_transport(monkeypatch, candidate, kind):
    scope = selected(kind, candidate)
    runtime = registry(scope, "MOCK")

    def forbidden(*args, **kwargs):
        pytest.fail("Unapproved origin reached transport construction")

    monkeypatch.setattr(sync_runtime, "QuilttProfileClient", forbidden)
    monkeypatch.setattr(sync_runtime, "QuilttClient", forbidden)
    with pytest.raises(TerminalFailure, match="reader_configuration_denied"):
        async with reader_factory(runtime, kind)(scope):
            pytest.fail("Unapproved origin yielded a reader")


@pytest.mark.parametrize("approved", ["MOCK", "PLAID"])
@pytest.mark.parametrize("candidate", ["MX", "FINICITY"])
@pytest.mark.parametrize("collection", ["connections", "accounts"])
async def test_unapproved_sibling_rejects_whole_connector_inventory(
    approved, candidate, collection, caplog
):
    data = origin_payload("connector", approved)
    foreign = deepcopy(data[collection][0])
    foreign.update(id=foreign["id"] + "Canary", provider=candidate)
    data[collection].append(foreign)
    port = origin_client(approved, data)
    try:
        with pytest.raises(QuilttFailure) as failed:
            await origin_read(port, "connector")
        assert failed.value.code in {ErrorCode.DENIED, ErrorCode.INVALID_RESPONSE}
        assert foreign["id"] not in caplog.text + str(failed.value)
    finally:
        await port.aclose()


@pytest.mark.parametrize("mode", ["PROD", "PRODUCTION", "sandbox", "UNKNOWN"])
async def test_wrong_environment_never_issues_connector_session(mode, caplog):
    paths = []

    def respond(request):
        paths.append(request.url.path)
        return reply(environment(mode))

    port = client(respond)
    try:
        with pytest.raises(ProviderError) as failed:
            await port.issue(ProfileReceipt(id="p_Synthetic", uuid=uuid4()))
        assert failed.value.code == ErrorCode.DENIED
        assert paths == ["/v1/introspect/api_key"]
        assert KEY not in caplog.text + str(failed.value)
    finally:
        await port.aclose()
