"""P2-28. Candidate labels are adversarial inputs, never proof of wire values."""

from copy import deepcopy
from uuid import uuid4

import pytest
from fincopilot_api.providers import sync_runtime
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.quiltt import (
    ProfileReceipt,
    QuilttClient,
    QuilttConfig,
    QuilttFailure,
)
from fincopilot_api.worker.store import TerminalFailure
from pydantic import ValidationError
from test_profile_client import KEY, client, environment, reply
from test_quiltt_client import approval, config, origin_client, origin_payload, origin_read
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


@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
@pytest.mark.parametrize(
    "change",
    [
        {"schema_sha256": "b" * 64},
        {"dashboard_rechecked": False},
        {"dashboard_rechecked": 1},
        {"rights_confirmed": False},
        {"no_charge_confirmed": False},
        {"mx_enrichment": True},
        {"history": True},
        {"refresh": True},
        {"reference": "other"},
        {"origin": "MOCK"},
    ],
)
def test_new_routes_require_independent_reviewed_sandbox_approval(origin, change):
    pin = approval(origin)
    pin.update(change)
    with pytest.raises(ValidationError):
        QuilttConfig(
            reference="fixture",
            api_key=KEY,
            expected_connectivity_origin=origin,
            reviewed_sandbox=pin,
        )


@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
def test_reviewed_configuration_must_match_every_available_scope_field(origin):
    pin = approval(origin)
    protected = QuilttConfig(
        reference="fixture", api_key=KEY, expected_connectivity_origin=origin, reviewed_sandbox=pin
    )
    context = {
        key: pin[key] for key in ("tenant_id", "environment_id", "connector_id", "configuration_id")
    }
    protected.require_reviewed_scope(**context)
    for key, replacement in (
        ("tenant_id", uuid4()),
        ("environment_id", "env_other"),
        ("connector_id", "another"),
        ("configuration_id", uuid4()),
    ):
        with pytest.raises(ValueError):
            protected.require_reviewed_scope(**dict(context, **{key: replacement}))


@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
@pytest.mark.parametrize("kind", ["bank", "balance", "enrichment"])
async def test_changed_environment_in_registry_denied_before_request(monkeypatch, kind, origin):
    scope = selected(kind, origin)
    runtime = registry(scope, origin)
    bad = runtime.sources[0].model_copy(update={"environment_id": "env_other"})
    forged = runtime.model_copy(update={"sources": (bad,)})

    def forbidden(*args, **kwargs):
        pytest.fail("Unapproved environment reached transport construction")

    monkeypatch.setattr(sync_runtime, "QuilttProfileClient", forbidden)
    with pytest.raises(TerminalFailure, match="reader_configuration_denied"):
        async with reader_factory(forged, kind)(scope):
            pytest.fail("Unapproved environment yielded a reader")
