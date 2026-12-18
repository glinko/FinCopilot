"""Synthetic capability evidence using the observed Sandbox schema. No production-code connector activation."""

from uuid import uuid4

import pytest
from fincopilot_api import quiltt_capabilities as capabilities
from fincopilot_api.providers.contracts import ProviderError
from fincopilot_api.providers.quiltt import VERSION, QuilttConfig
from pydantic import ValidationError

FIXTURES = {"mx": "MX", "finicity": "FINICITY"}


def evidence(upstream):
    origin = FIXTURES[upstream]
    pin = dict(
        tenant_id=uuid4(),
        configuration_id=uuid4(),
        environment_id="env_Synthetic",
        connector_id="synthetic",
        upstream=upstream,
        origin=origin,
        schema_sha256=capabilities.SCHEMA_SHA256,
    )
    observed = dict(
        pin=pin.copy(),
        api_version=VERSION,
        mode="SANDBOX",
        products=("balances", "transactions"),
        owned=True,
        current_rights=True,
        within_quota=True,
        no_charge_confirmed=True,
        mx_enrichment=False,
    )
    initial = dict(
        tenant_id=pin["tenant_id"],
        configuration_id=pin["configuration_id"],
        profile_id="p_Synthetic",
        actor_id=uuid4(),
        attempt_id=uuid4(),
        exclusive_owner=True,
        consent_current=True,
        complete=True,
        accounts=(),
        connections=(),
    )
    final = dict(
        initial,
        connections=(dict(id="conn_One", provider=origin, status="SYNCED"),),
        accounts=tuple(
            dict(id="acct_" + n, provider=origin, connection_id="conn_One") for n in ("A", "B")
        ),
    )
    return dict(approved=pin, observed=observed, before=initial, after=final)


def reject(case):
    with pytest.raises(ProviderError) as error:
        capabilities.check_capability_evidence(**case)
    assert str(error.value) == "denied"
    assert error.value.__context__ is None


@pytest.mark.parametrize("upstream", FIXTURES)
def test_matching_synthetic_evidence_cannot_enable_reader(upstream):
    case = evidence(upstream)
    assert capabilities.check_capability_evidence(**case) is None
    with pytest.raises(ValidationError):
        QuilttConfig(
            reference="example",
            api_key="synthetic-key-only",
            expected_connectivity_origin=FIXTURES[upstream],
        )


@pytest.mark.parametrize("upstream", FIXTURES)
@pytest.mark.parametrize("origin", ["OTHER", "PLAID", "MOCK", "mx", "Finicity", "swapped"])
def test_no_alias_or_origin_substitution_even_if_all_evidence_agrees(upstream, origin):
    case = evidence(upstream)
    if origin == "swapped":
        origin = next(value for key, value in FIXTURES.items() if key != upstream)
    case["approved"]["origin"] = case["observed"]["pin"]["origin"] = origin
    case["after"]["connections"][0]["provider"] = origin
    for row in case["after"]["accounts"]:
        row["provider"] = origin
    reject(case)


@pytest.fixture(params=FIXTURES)
def sample(request):
    return evidence(request.param)


@pytest.mark.parametrize(
    "overrides",
    [
        {"mode": "PROD"},
        {"mode": "unknown"},
        {"api_version": "other"},
        {"products": ("balances", "transactions", "history")},
        {"products": ("balances", "transactions", "refresh")},
        {"mx_enrichment": True},
        {"owned": False},
        {"current_rights": False},
        {"within_quota": False},
        {"no_charge_confirmed": False},
        {"no_charge_confirmed": 1},
        {"api_key": "private-example"},
    ],
)
def test_reject_unowned_unknown_billable_or_unnecessary_material(sample, overrides):
    sample["observed"].update(overrides)
    reject(sample)


@pytest.mark.parametrize(
    "overrides",
    [
        {"schema_sha256": "b" * 64},
        {"environment_id": "env_Other"},
        {"connector_id": "another"},
        {"configuration_id": uuid4()},
        {"tenant_id": uuid4()},
        {"origin": "OTHER"},
    ],
)
def test_protected_pin_is_per_configuration(sample, overrides):
    sample["observed"]["pin"].update(overrides)
    reject(sample)


@pytest.mark.parametrize(
    "overrides",
    [
        {"actor_id": uuid4()},
        {"tenant_id": uuid4()},
        {"configuration_id": uuid4()},
        {"attempt_id": uuid4()},
        {"profile_id": "p_Other"},
        {"consent_current": False},
        {"exclusive_owner": False},
        {"complete": False},
        {"accounts": ()},
        {"connections": ()},
    ],
)
def test_stale_foreign_unverified_or_partial_inventory(sample, overrides):
    sample["after"].update(overrides)
    reject(sample)


def test_check_all_rows_and_never_treat_existing_profile_as_empty(sample):
    before, after = sample["before"], sample["after"]
    accounts = after["accounts"]
    a, b = accounts
    other = next(v for v in FIXTURES.values() if v != b["provider"])
    for last in (a, dict(b, provider=other), dict(b, connection_id="conn_Other")):
        after["accounts"] = (a, last)
        reject(sample)
    after["accounts"] = accounts
    after["connections"] *= 2
    reject(sample)
    after["connections"] = after["connections"][:1]
    before["accounts"] = accounts
    reject(sample)
    before["accounts"] = ()
    before["connections"] = after["connections"]
    reject(sample)


def test_connected_is_not_observed_wire_status(sample):
    sample["after"]["connections"][0]["status"] = "CONNECTED"
    reject(sample)


def test_identical_unreviewed_schema_is_not_a_pin(sample):
    sample["approved"]["schema_sha256"] = sample["observed"]["pin"]["schema_sha256"] = "b" * 64
    reject(sample)


@pytest.mark.parametrize("stage", ["environment", "schema"])
def test_metadata_probe_has_no_financial_path_or_private_diagnostics(
    stage, tmp_path, monkeypatch, capsys
):
    import runpy
    import sys
    from pathlib import Path

    probe = Path(__file__).resolve().parents[3] / "scripts/verify-quiltt-capabilities.py"
    main = runpy.run_path(str(probe))["main"]
    calls = []

    class Fake:
        def __init__(self, *args):
            pass

        def verify_environment(self):
            calls.append("environment")
            if stage == "environment":
                raise ValueError("private test detail")

        def request(self, scope, verb, path, body):
            calls.append((scope, verb, path, body))
            return 200, {"errors": [{"message": "private test detail"}]}

    (tmp_path / "quiltt-connector-env.private.json").write_text(
        '{"environment_id":"env_Synthetic"}'
    )
    monkeypatch.setattr(sys, "argv", [str(probe), "--private-directory", str(tmp_path)])
    monkeypatch.setattr(
        runpy,
        "run_path",
        lambda _: {
            "ProfileCleanupPort": Fake,
            "VERSION": "2026-04-01",
            "Client": Fake,
            "load_secret": lambda _: "synthetic",
            "unique_object": dict,
        },
    )
    assert main() == 1
    assert capsys.readouterr().out == "Quiltt Sandbox capability metadata unavailable or changed\n"
    if stage == "environment":
        assert calls == ["environment"]
    else:
        assert len(calls) == 2 and calls[0] == "environment"
        scope, verb, path, body = calls[1]
        assert (scope, verb, path) == ("api", "POST", "/v1/graphql")
        assert set(body) == {"query"}
        query = body["query"]
        assert query.startswith("query CapabilityContract {")
        assert query.count(":__type(") == 9
        assert all(
            field not in query for field in ("mutation", "profile", "accounts", "transactions")
        )


@pytest.mark.parametrize(
    "change",
    [
        "none",
        "environment",
        "connector",
        "production",
        "live",
        "extra",
        "express",
        "substitute",
        "depth",
        "number",
        "duplicate",
        "missing",
        "invalid_host",
        "redirect",
        "large",
    ],
)
def test_public_connector_metadata_only(change, monkeypatch):
    import io
    import runpy
    import urllib.request
    from email.message import Message
    from pathlib import Path
    from unittest.mock import Mock

    scripts = Path(__file__).resolve().parents[3] / "scripts"
    check = runpy.run_path(str(scripts / "verify-quiltt-capabilities.py"))
    fixture = runpy.run_path(str(scripts / "quiltt-hosted-fixture.py"))
    unique = fixture["unique_object"]
    html = """<div data-connector-id="synthetic" data-environment-id="env_Synthetic"
    data-environment-mode="SANDBOX" data-has-live-data="false" data-debug="false"
    data-settings='{"connect":{"finicity":{},"mx":{"disableSearch":false},"express":false,
    "products":{"accountBalancesAndTransactions":{"required":true,"depth":3}},
    "exitMetadata":false}}'></div>"""
    replacements = {
        "environment": ("env_Synthetic", "env_other"),
        "connector": ("synthetic", "different"),
        "production": ("SANDBOX", "PRODUCTION"),
        "live": ('live-data="false"', 'live-data="true"'),
        "extra": ('"products":{', '"products":{"investments":{},'),
        "express": ('"express":false', '"express":true'),
        "substitute": ('"mx"', '"plaid"'),
        "depth": ('"depth":3', '"depth":24'),
        "number": ('"required":true', '"required":1'),
        "duplicate": ('"mx":', '"mx":{},"mx":'),
        "missing": ("data-connector-id", "data-other"),
    }
    if change in replacements:
        html = html.replace(*replacements[change])
    if change == "large":
        html += " " * 524289
    response = io.BytesIO(html.encode())
    response.status = 200
    response.headers = Message()
    response.headers["Content-Type"] = "text/html"
    opener = Mock()
    opener.open.return_value = response
    build = Mock(return_value=opener)
    monkeypatch.setattr(urllib.request, "build_opener", build)
    if change == "redirect":
        opener.open.side_effect = lambda *a, **kw: build.call_args.args[0]().redirect_request()
    connector = "synthetic" if change != "invalid_host" else "host.invalid/path"
    if change == "none":
        check["check_public_connector"](connector, "env_Synthetic", unique)
        request = opener.open.call_args.args[0]
        assert request.full_url == "https://synthetic.quiltt.app/"
        assert request.get_method() == "GET" and request.data is None
        assert set(k.lower() for k in request.headers) == {"user-agent"}
    else:
        with pytest.raises(fixture["FixtureFailure"] if change == "duplicate" else ValueError):
            check["check_public_connector"](connector, "env_Synthetic", unique)
    assert opener.open.call_count == (0 if change == "invalid_host" else 1)
