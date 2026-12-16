"""Execute the actual read-only catalog main with an isolated issuer transport."""

import importlib.util
import io
import json
import sys
import urllib.parse
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[3] / "scripts/probe-identity-provider.py"
SPEC = importlib.util.spec_from_file_location("identity_catalog_probe", PATH)
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)


@pytest.fixture
def catalog(settings, monkeypatch):
    root = "http://keycloak:8080"
    realm = "/admin/realms/fincopilot-dev"
    fixtures = {
        "/realms/master/protocol/openid-connect/token": {
            "access_token": "private-catalog-unit-token"
        },
        "/admin/serverinfo": {
            "systemInfo": {"version": "26.8.2"},
            "identityProviders": [{"id": name} for name in ("google", "facebook", "oidc")],
        },
        realm: {
            "realm": "fincopilot-dev",
            "enabled": True,
            "resetPasswordAllowed": False,
            "registrationEmailAsUsername": False,
        },
        realm + "/authentication/authenticator-providers": [
            {"id": name}
            for name in ("reset-credential-email", "reset-password", "auth-username-password-form")
        ],
        realm + "/authentication/required-actions": [
            {"alias": name} for name in ("VERIFY_EMAIL", "UPDATE_PASSWORD", "UPDATE_EMAIL")
        ],
        realm + "/identity-provider/instances": [],
    }
    calls = []

    class Response:
        def __init__(self, data):
            self.data = json.dumps(data).encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, limit):
            assert limit == 2_000_001
            return self.data

    class Opener:
        def open(self, request, *, timeout):
            assert timeout == 5 and request.full_url.startswith(root + "/")
            path = request.full_url[len(root) :]
            assert path in fixtures
            calls.append(request)
            if request.data is not None:
                assert path == "/realms/master/protocol/openid-connect/token"
                body = urllib.parse.parse_qs(request.data.decode())
                assert body == {
                    "client_id": ["admin-cli"],
                    "grant_type": ["password"],
                    "username": ["p238-owned-operator"],
                    "password": ["7" * 64],
                }
            else:
                assert request.get_header("Authorization") == "Bearer private-catalog-unit-token"
            return Response(fixtures[path])

    def opener(proxy, redirect):
        assert isinstance(proxy, PROBE.urllib.request.ProxyHandler) and proxy.proxies == {}
        assert isinstance(redirect, PROBE.NoRedirect)
        return Opener()

    monkeypatch.setattr(PROBE.urllib.request, "build_opener", opener)
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(json.dumps({"instance_id": settings.instance_id, "password": "7" * 64})),
    )
    return fixtures, calls, realm


@pytest.mark.parametrize("enabled", [False, True])
def test_catalog_main_reports_actual_reset_mode_without_delivery_or_provider_claim(
    settings, catalog, monkeypatch, capsys, enabled
):
    fixtures, calls, realm = catalog
    monkeypatch.setattr(
        PROBE,
        "load_settings",
        lambda: settings.model_copy(update={"sandbox_credential_revocation": enabled}),
    )
    fixtures[realm]["resetPasswordAllowed"] = enabled
    PROBE.main()
    output = capsys.readouterr()
    result = json.loads(output.out)
    assert result["reset_password_enabled"] is enabled
    assert result["smtp_configured"] is False
    assert result["actual_external_delivery_or_provider_login_verified"] is False
    assert result["configured_external_identity_providers"] == 0
    assert result["scope"] == "owned-L1-installed-catalog-only"
    assert len(calls) == 6 and output.err == ""
    assert "7" * 64 not in output.out and "private-catalog-unit-token" not in output.out


@pytest.mark.parametrize(
    "expected,actual",
    [(False, True), (True, False), (False, 0), (True, 1), (False, None), (True, "true")],
)
def test_catalog_rejects_mismatched_missing_or_coerced_reset_mode(
    settings, catalog, monkeypatch, capsys, expected, actual
):
    fixtures, _, realm = catalog
    monkeypatch.setattr(
        PROBE,
        "load_settings",
        lambda: settings.model_copy(update={"sandbox_credential_revocation": expected}),
    )
    fixtures[realm]["resetPasswordAllowed"] = actual
    with pytest.raises(AssertionError):
        PROBE.main()
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    "negative",
    ["smtp", "external_provider", "version", "verify_email", "reset_handler", "legacy_username"],
)
def test_optin_keeps_all_catalog_no_external_and_legacy_guards(
    settings, catalog, monkeypatch, capsys, negative
):
    _, _, realm = catalog
    # Mutate the transport's real fixture dictionary, not a replacement probe.
    original = catalog[0]
    original[realm]["resetPasswordAllowed"] = True
    monkeypatch.setattr(
        PROBE,
        "load_settings",
        lambda: settings.model_copy(update={"sandbox_credential_revocation": True}),
    )
    if negative == "smtp":
        original[realm]["smtpServer"] = {"host": "unapproved.invalid"}
    elif negative == "external_provider":
        original[realm + "/identity-provider/instances"] = [{"alias": "configured"}]
    elif negative == "version":
        original["/admin/serverinfo"]["systemInfo"]["version"] = "different"
    elif negative == "verify_email":
        original[realm + "/authentication/required-actions"] = [{"alias": "UPDATE_PASSWORD"}]
    elif negative == "reset_handler":
        original[realm + "/authentication/authenticator-providers"] = [
            {"id": "auth-username-password-form"}
        ]
    else:
        original[realm]["registrationEmailAsUsername"] = True
    with pytest.raises(AssertionError):
        PROBE.main()
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    "change",
    [
        "valid",
        "other_run",
        "other_provider",
        "no_signature",
        "token_storage",
        "auto_trust",
        "legacy_link",
    ],
)
def test_owned_broker_catalog_is_exclusive(settings, catalog, monkeypatch, capsys, change):
    fixtures, _, realm = catalog
    monkeypatch.setattr(
        PROBE,
        "load_settings",
        lambda: settings.model_copy(update={"sandbox_credential_revocation": True}),
    )
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(
            json.dumps(
                {"instance_id": settings.instance_id, "password": "7" * 64, "owned_broker": True}
            )
        ),
    )
    fixtures[realm].update(
        browserFlow="owned-browser",
        attributes={
            "fincopilot.broker.instance": settings.instance_id
            if change != "other_run"
            else "foreign"
        },
    )
    fixtures[realm + "/authentication/authenticator-providers"].append({"id": "fincopilot-broker"})
    fixtures[realm + "/authentication/required-actions"] = [
        {"alias": "idp_link", "enabled": change == "legacy_link"}
    ]
    fixtures[realm + "/identity-provider/instances"] = [
        {
            "alias": "owned-oidc",
            "providerId": "oidc",
            "enabled": True,
            "storeToken": change == "token_storage",
            "trustEmail": change == "auto_trust",
            "firstBrokerLoginFlowAlias": "owned-first-broker",
            "config": {
                "issuer": "http://localhost:18080/realms/owned-upstream"
                if change != "other_provider"
                else "https://foreign.invalid",
                "validateSignature": "false" if change == "no_signature" else "true",
                "pkceMethod": "S256",
            },
        }
    ]
    if change == "valid":
        PROBE.main()
        assert json.loads(capsys.readouterr().out)["owned_broker"] is True
    else:
        with pytest.raises(AssertionError):
            PROBE.main()
        assert capsys.readouterr().out == ""


@pytest.mark.parametrize("social", ["google", "facebook", "apple"])
@pytest.mark.parametrize(
    "fault", ["none", "callback", "token", "alias", "factory", "retention", "pkce", "protocol"]
)
def test_social_catalog_rejects_authority_drift(
    settings, catalog, monkeypatch, capsys, social, fault
):
    from test_identity_broker_fixture import M

    fixtures, _, realm = catalog
    current = fixtures[realm]
    nonce = settings.instance_id
    current.update(
        realm="fincopilot-dev",
        id="fc-" + nonce,
        attributes={"fincopilot.capture.instance": nonce},
        clients=[
            {"clientId": "fincopilot-api"},
            {"clientId": "fincopilot-bff", "protocolMappers": []},
        ],
    )
    upstream = M.configure(
        current,
        nonce,
        {actor: str(i) * 32 for i, actor in enumerate(sorted(M.ACTORS), 1)},
        "a" * 64,
    )
    subjects = {
        u["username"]: "000900719925474099" + str(i) for i, u in enumerate(upstream["users"], 1)
    }
    M.social_fixture(current, upstream, social, subjects)
    fixtures[realm + "/authentication/authenticator-providers"].append({"id": "fincopilot-broker"})
    fixtures[realm + "/identity-provider/instances"] = current["identityProviders"]
    (row,) = current["identityProviders"]
    config = row["config"]
    match fault:
        case "callback":
            config["authorizationUrl"] += "/other"
        case "token":
            config["tokenUrl"] = "https://other.invalid/token"
        case "alias":
            current["attributes"]["fincopilot.broker.alias"] = "owned-oidc"
        case "factory":
            row["providerId"] = "facebook"
        case "retention":
            config["storeTokenInSession"] = "true"
        case "pkce":
            config["pkceEnabled"] = "false"
        case "protocol":
            if social == "google":
                config["disableNonce"] = "true"
            else:
                config["issuer"] = "https://other.invalid"
    monkeypatch.setattr(
        PROBE,
        "load_settings",
        lambda: settings.model_copy(
            update={"sandbox_credential_revocation": True, "sandbox_social": True}
        ),
    )
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(
            json.dumps(
                {"instance_id": nonce, "password": "7" * 64, "owned_broker": True, "social": social}
            )
        ),
    )
    if fault == "none":
        PROBE.main()
        assert json.loads(capsys.readouterr().out)["owned_broker"] is True
    else:
        with pytest.raises(AssertionError):
            PROBE.main()
        assert not capsys.readouterr().out
