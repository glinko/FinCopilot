"""Metadata-only status orchestration; actual RLS/writers run in PG integration."""

from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fincopilot_api import quiltt_status as status
from fincopilot_api.connectors import ConnectorFailure
from fincopilot_api.provider_usage import METER
from fincopilot_api.provider_usage import attempt as measured_attempt
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.quiltt import ConnectorSnapshot, ProfileReceipt, ServerProfile
from fincopilot_api.sandbox_connector import SandboxConnector


def proof():
    return status.StatusProof(
        binding=uuid4(),
        workspace=uuid4(),
        remote_uuid=uuid4(),
        external_profile="p_Synthetic",
        external_connection="conn_Synthetic",
        origin="plaid",
        accounts=("acct_First", "acct_Second"),
        generation=1,
        revision=0,
        fingerprint=b"private-source-proof",
    )


def snapshot(raw="SYNCED", at=None):
    return ConnectorSnapshot.model_validate(
        {
            "connections": [{"id": "conn_Synthetic", "provider": "PLAID", "status": raw, "at": at}],
            "accounts": [
                {
                    "id": identity,
                    "provider": "PLAID",
                    "kind": "DEPOSITORY",
                    "currencyCode": "USD",
                    "connection": {"id": "conn_Synthetic"},
                }
                for identity in ("acct_First", "acct_Second")
            ],
        }
    )


@pytest.fixture
def flow(monkeypatch):
    original = proof()
    events, writes = [], []
    mutable = SimpleNamespace(
        source=original,
        depth=0,
        saved=False,
        save_result=True,
        proof_calls=0,
        after_read=None,
        before_http=None,
        post_write=None,
        receipt=snapshot(),
        remote=ProfileReceipt(id="p_Synthetic", uuid=original.remote_uuid),
    )
    tenant, actor_id, identity, configuration = uuid4(), uuid4(), uuid4(), uuid4()
    service = SimpleNamespace(
        config=SimpleNamespace(
            tenant_id=tenant,
            configuration_id=configuration,
            provider=SimpleNamespace(
                reference="owned_status", expected_connectivity_origin="PLAID"
            ),
        ),
        factory=object(),
        cleanup_healthy=True,
    )

    class Session:
        async def scalar(self, sql, params):
            assert "app.lifecycle_observe" in str(sql)
            assert mutable.depth == 1
            events.append("observe")
            writes.append(params)
            if mutable.save_result:
                mutable.saved = True
                if mutable.post_write:
                    mutable.post_write()
            return mutable.save_result

    @asynccontextmanager
    async def transaction(actual_actor, actual_tenant):
        assert actual_actor.id == actor_id and actual_tenant == tenant
        assert mutable.depth == 0, "Source transactions must not nest across network work"
        mutable.depth += 1
        events.append("begin")
        try:
            yield SimpleNamespace(session=Session())
        finally:
            events.append("end")
            mutable.depth -= 1

    service.transaction = transaction

    async def current(_context, actual_config, actual_identity):
        assert (
            mutable.depth == 1 and actual_identity == identity and actual_config is service.config
        )
        mutable.proof_calls += 1
        events.append("proof")
        return replace(mutable.source, revision=mutable.source.revision + int(mutable.saved))

    class Meter:
        def __init__(
            self, factory, principal, selected_tenant, workspace, selected_configuration, authorize
        ):
            assert (
                factory is service.factory
                and principal.id == actor_id
                and selected_tenant == tenant
            )
            assert workspace == original.workspace and selected_configuration == configuration
            self.authorize = authorize

        async def reserve(self, operation, key):
            assert operation in {"profile_read", "inventory"}
            async with transaction(SimpleNamespace(id=actor_id), tenant) as context:
                await self.authorize(context)
            events.append("meter:" + operation)
            return key

        async def finish(self, _identity, outcome, _duration):
            events.append("meter-finish:" + outcome)

    async def remote_get(remote_uuid):
        assert mutable.depth == 0 and remote_uuid == original.remote_uuid
        assert METER.get() is not None
        if mutable.before_http:
            mutable.before_http()
        async with measured_attempt("profile_read"):
            events.append("profile-http")
            assert mutable.depth == 0
            return mutable.remote

    async def read(server):
        assert isinstance(server, ServerProfile) and server.profile_id == "p_Synthetic"
        assert server.configuration_ref == "owned_status" and mutable.depth == 0
        async with measured_attempt("inventory"):
            events.append("inventory-http")
            assert mutable.depth == 0
            if mutable.after_read:
                mutable.after_read()
            return mutable.receipt

    async def view(_context, actual_identity, sandbox_enabled=False):
        assert mutable.depth == 1 and actual_identity == identity and sandbox_enabled
        events.append("view")
        return SimpleNamespace(revision=1, provider_observed_at=mutable.receipt.connections[0].at)

    service.port = SimpleNamespace(
        configuration=lambda: ("quiltt", "sandbox", "owned_status"), get=remote_get
    )
    service.reader = SimpleNamespace(connector_snapshot=read)
    monkeypatch.setattr(status, "current_proof", current)
    monkeypatch.setattr(status, "OwnerMeter", Meter)
    monkeypatch.setattr(status.lifecycle, "current", view)
    return SimpleNamespace(
        service=service,
        mutable=mutable,
        original=original,
        actor=SimpleNamespace(id=actor_id),
        tenant=tenant,
        identity=identity,
        events=events,
        writes=writes,
    )


async def observe(flow):
    return await SandboxConnector.check_connection(
        flow.service, flow.actor, flow.tenant, flow.identity
    )


@pytest.mark.parametrize("raw", ["SYNCED", "SYNCING", "INITIALIZING", "UNRECOGNIZED_VENDOR_STATE"])
@pytest.mark.parametrize("observed_at", [None, datetime(2026, 12, 14, tzinfo=timezone.utc)])
async def test_status_read_uses_real_metadata_and_nullable_time_without_source_gate_or_token(
    flow, raw, observed_at
):
    flow.mutable.receipt = snapshot(raw, observed_at)
    view = await observe(flow)
    assert flow.writes == [
        {"id": flow.identity, "generation": 1, "revision": 0, "raw": raw, "at": observed_at}
    ]
    assert view.provider_observed_at == observed_at
    assert flow.mutable.proof_calls == 5  # preflight, both attempts, persistence, precommit
    assert (
        flow.events.index("profile-http")
        < flow.events.index("inventory-http")
        < flow.events.index("observe")
        < flow.events.index("view")
    )
    assert METER.get() is None
    assert str(flow.original.remote_uuid) not in repr(flow.original)


@pytest.mark.parametrize(
    "change",
    [
        {"accounts": ("acct_First",)},
        {"external_connection": "conn_Other"},
        {"origin": "mock"},
    ],
)
def test_metadata_inventory_cannot_expand_or_cross_origin(change):
    with pytest.raises(ConnectorFailure):
        status.observation(replace(proof(), **change), snapshot())


@pytest.mark.parametrize(
    "field,value",
    [
        ("fingerprint", b"changed-consent-config-or-inventory"),
        ("revision", 2),
        ("generation", 2),
    ],
)
async def test_changed_authority_or_lifecycle_after_http_prevents_observation(flow, field, value):
    flow.mutable.after_read = lambda: setattr(
        flow.mutable, "source", replace(flow.original, **{field: value})
    )
    with pytest.raises(ConnectorFailure) as failure:
        await observe(flow)
    assert failure.value.status == 409 and flow.writes == []
    assert "inventory-http" in flow.events and "view" not in flow.events


async def test_false_observation_cas_never_returns_a_healthy_result(flow):
    flow.mutable.save_result = False
    with pytest.raises(ConnectorFailure):
        await observe(flow)
    assert len(flow.writes) == 1 and "view" not in flow.events


async def test_changed_source_at_precommit_fails_instead_of_returning_status(flow):
    flow.mutable.post_write = lambda: setattr(
        flow.mutable, "source", replace(flow.original, fingerprint=b"changed")
    )
    with pytest.raises(ConnectorFailure):
        await observe(flow)
    assert "observe" in flow.events and "view" not in flow.events


async def test_remote_profile_identity_mismatch_prevents_inventory_read(flow):
    flow.mutable.remote = ProfileReceipt(id="p_Foreign", uuid=flow.original.remote_uuid)
    with pytest.raises(ConnectorFailure):
        await observe(flow)
    assert "inventory-http" not in flow.events and flow.writes == []


async def test_meter_rechecks_changed_source_before_any_upstream_dispatch(flow):
    flow.mutable.before_http = lambda: setattr(
        flow.mutable, "source", replace(flow.original, fingerprint=b"revoked-before-dispatch")
    )
    with pytest.raises(ConnectorFailure):
        await observe(flow)
    assert "profile-http" not in flow.events and "inventory-http" not in flow.events
    assert flow.writes == [] and METER.get() is None


async def test_failed_transport_is_not_replaced_by_synced_or_a_captured_session(flow):
    async def failed(_server):
        raise ProviderError(ErrorCode.UNAVAILABLE)

    flow.service.reader.connector_snapshot = failed
    with pytest.raises(ProviderError):
        await observe(flow)
    assert flow.writes == [] and METER.get() is None


async def test_unhealthy_cleanup_or_mismatched_installed_configuration_does_not_send(flow):
    flow.service.cleanup_healthy = False
    with pytest.raises(ConnectorFailure):
        await observe(flow)
    assert flow.events == []
    flow.service.cleanup_healthy = True
    flow.service.port.configuration = lambda: ("quiltt", "sandbox", "another")
    with pytest.raises(ConnectorFailure):
        await observe(flow)
    assert flow.events == []
