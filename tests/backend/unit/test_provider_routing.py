from dataclasses import FrozenInstanceError, replace
from uuid import uuid4

import pytest
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.routing import Operation, ProviderRef, RoutePlan


def fixture():
    tenant = uuid4()
    data = ProviderRef(tenant, "quiltt", "sandbox", "data")
    enrich = ProviderRef(tenant, "quiltt-fingoal", "sandbox", "enrichment")
    alternative = ProviderRef(tenant, "other-enrichment", "sandbox", "alternative")
    plan = RoutePlan(
        tenant,
        1,
        data,
        data,
        data,
        enrich,
        "embedded",
        embedded_source=data,
        upstream_enrichment_enabled=True,
    )
    available = {
        data: frozenset({Operation.ACCOUNTS, Operation.BALANCES, Operation.TRANSACTIONS}),
        enrich: frozenset({Operation.ENRICHMENT}),
        alternative: frozenset({Operation.ENRICHMENT}),
    }
    return plan, available, alternative


def test_enrichment_replacement_does_not_change_data_bindings():
    plan, available, other = fixture()
    changed = replace(
        plan,
        revision=2,
        enrichment=other,
        enrichment_mode="external",
        embedded_source=None,
        external_processing_approved=True,
        upstream_enrichment_enabled=False,
    )
    plan.validate(available, 1)
    changed.validate(available, 2)
    for op in [Operation.ACCOUNTS, Operation.BALANCES, Operation.TRANSACTIONS]:
        assert changed.select(op) == plan.select(op)
    assert changed.select(Operation.ENRICHMENT) == other
    with pytest.raises(FrozenInstanceError):
        changed.revision = 3


def test_cross_provider_bank_data_needs_explicit_account_mapping_reference():
    plan, available, _ = fixture()
    other = ProviderRef(plan.tenant_id, "plaid", "sandbox", "other-data")
    available[other] = frozenset({Operation.BALANCES})
    mixed = replace(plan, balances=other)
    with pytest.raises(ProviderError) as error:
        mixed.validate(available, 1)
    assert error.value.code == ErrorCode.DENIED
    # A reference is only structural: the future dispatcher must verify it in DB.
    replace(mixed, account_mapping_ref=uuid4()).validate(available, 1)


def test_no_duplicate_enrichment_processing_without_upstream_reconfiguration():
    plan, available, other = fixture()
    changed = replace(
        plan, enrichment=other, enrichment_mode="external", external_processing_approved=True
    )
    with pytest.raises(ProviderError):
        changed.validate(available, 1)
    replace(changed, upstream_enrichment_enabled=False).validate(available, 1)
    with pytest.raises(ProviderError):
        replace(
            changed, upstream_enrichment_enabled=False, external_processing_approved=False
        ).validate(available, 1)


def test_capability_tenant_and_policy_revision_are_explicit():
    plan, available, _ = fixture()
    for bad in [replace(plan, tenant_id=uuid4()), replace(plan, revision=True)]:
        with pytest.raises(ProviderError):
            bad.validate(available, 1)
    for expected in [2, True]:
        with pytest.raises(ProviderError):
            plan.validate(available, expected)
    with pytest.raises(ProviderError) as error:
        plan.validate({}, 1)
    assert error.value.code == ErrorCode.UNSUPPORTED


def test_unknown_upstream_processing_is_not_assumed_disabled():
    plan, available, other = fixture()
    changed = replace(
        plan,
        enrichment=other,
        enrichment_mode="external",
        external_processing_approved=True,
        upstream_enrichment_enabled=None,
    )
    with pytest.raises(ProviderError) as error:
        changed.validate(available, 1)
    assert error.value.code == ErrorCode.DENIED
    assert str(plan.tenant_id) not in repr(plan) + repr(other)


def test_incompatible_embedded_binding_and_incomplete_selection_fail():
    plan, available, other = fixture()
    for changed in [
        replace(plan, embedded_source=other),
        replace(plan, enrichment=None),
        replace(plan, enrichment_mode="none"),
    ]:
        with pytest.raises(ProviderError):
            changed.validate(available, 1)
    none = replace(plan, enrichment=None, enrichment_mode="none", embedded_source=None)
    none.validate(available, 1)
    assert none.select(Operation.ENRICHMENT) is None


def test_routing_references_cannot_activate_production_or_dynamic_code():
    tenant = uuid4()
    for adapter, environment, reference in [
        ("https://evil.invalid", "sandbox", "fixture"),
        ("quiltt", "production", "fixture"),
        ("quiltt", "sandbox", "../secret"),
    ]:
        with pytest.raises(ProviderError):
            ProviderRef(tenant, adapter, environment, reference)
