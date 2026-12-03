from uuid import uuid4

import pytest
from fincopilot_api.provider_namespace import verified_legacy_namespaces


def entry(connection, tenant, namespace=None, **changes):
    return {"connection_id": str(connection), "tenant_id": str(tenant),
            "namespace_id": str(namespace or uuid4()), "provider": "mock",
            "environment": "synthetic", "configuration_ref": "reviewed_mock", **changes}


def test_empty_database_requires_no_inferred_default_namespace():
    assert verified_legacy_namespaces([], {}) == {}


def test_same_configuration_is_independent_in_two_tenants():
    a, b, ta, tb = (uuid4() for _ in range(4))
    result = verified_legacy_namespaces([entry(a, ta), entry(b, tb)], {a: ta, b: tb})
    assert result[a].tenant_id != result[b].tenant_id
    assert result[a].namespace_id != result[b].namespace_id
    assert result[a].configuration_ref == result[b].configuration_ref


@pytest.mark.parametrize("change", [
    {"provider": "plaid"}, {"environment": "production"},
    {"configuration_ref": "https://remote.invalid/secret"},
    {"configuration_ref": "x\nsecret"}, {"configuration_ref": ""},
    {"namespace_id": "invalid"}, {"secret": "must-not-accept"},
])
def test_invalid_or_unsupported_mapping_does_not_echo_values(change):
    connection, tenant = uuid4(), uuid4()
    with pytest.raises(ValueError) as error:
        verified_legacy_namespaces([entry(connection, tenant, **change)], {connection: tenant})
    assert str(error.value) == "Invalid reviewed provider namespace mapping"


def test_missing_duplicate_extra_and_foreign_tenant_mappings_reject():
    a, b, tenant, foreign = (uuid4() for _ in range(4))
    row = entry(a, tenant)
    for supplied in [[], [row, row], [entry(b, tenant)], [entry(a, foreign)], None]:
        with pytest.raises(ValueError):
            verified_legacy_namespaces(supplied, {a: tenant})


def test_namespace_cannot_alias_tenants_or_configurations():
    a, b, ta, tb, namespace = (uuid4() for _ in range(5))
    with pytest.raises(ValueError, match="namespace identity conflict"):
        verified_legacy_namespaces([entry(a, ta, namespace), entry(b, tb, namespace)], {a: ta, b: tb})
    with pytest.raises(ValueError, match="configuration identity conflict"):
        verified_legacy_namespaces([entry(a, ta), entry(b, ta)], {a: ta, b: ta})
    same = verified_legacy_namespaces([entry(a, ta, namespace), entry(b, ta, namespace)], {a: ta, b: ta})
    assert same[a] == same[b]
