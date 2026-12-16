"""Two synthetic realms share only the approved OIDC broker contract."""

import importlib.util
import secrets
from copy import deepcopy
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[3] / "scripts/identity-broker-fixture.py"
SPEC = importlib.util.spec_from_file_location("owned_broker", SOURCE)
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


@pytest.fixture
def fixture():
    nonce = secrets.token_hex(16)
    realm = {
        "realm": "fincopilot-dev",
        "id": "fc-" + nonce,
        "attributes": {"fincopilot.capture.instance": nonce},
        "clients": [
            {"clientId": "fincopilot-api"},
            {
                "clientId": "fincopilot-bff",
                "secret": secrets.token_hex(32),
                "protocolMappers": [{"name": "audience"}],
            },
        ],
        "users": [{"username": "demo"}],
        "registrationAllowed": True,
        "resetPasswordAllowed": True,
    }
    return realm, nonce, {actor: secrets.token_hex(32) for actor in M.ACTORS}, secrets.token_hex(32)


def test_mutual_trust_is_fixed_to_internal_issuer_and_exact_callback(fixture):
    realm, nonce, _, secret = fixture
    clients = deepcopy(realm["clients"])
    upstream = M.configure(*fixture)
    assert realm["clients"][:2] == clients
    assert realm["attributes"]["fincopilot.capture.instance"] == nonce
    assert realm["attributes"]["fincopilot.broker.instance"] == nonce
    assert upstream["realm"] == "owned-upstream"
    (provider,) = realm["identityProviders"]
    assert provider["providerId"] == "oidc" and provider["alias"] == "owned-oidc"
    assert not provider["trustEmail"] and not provider["storeToken"]
    assert not provider["addReadTokenRoleOnCreate"]
    config = provider["config"]
    client = upstream["clients"][0]
    assert client["clientId"] == config["clientId"] == "owned-broker"
    assert client["secret"] == config["clientSecret"] == secret
    assert client["redirectUris"] == [
        "http://localhost:18080/realms/fincopilot-dev/broker/owned-oidc/endpoint"
    ]
    assert config["issuer"] == "http://localhost:18080/realms/owned-upstream"
    assert config["authorizationUrl"] == config["issuer"] + "/protocol/openid-connect/auth"
    internal = "http://keycloak:8080/realms/owned-upstream/protocol/openid-connect/"
    assert config["tokenUrl"] == internal + "token" and config["jwksUrl"] == internal + "certs"
    assert config["useJwksUrl"] == config["validateSignature"] == config["pkceEnabled"] == "true"
    assert config["pkceMethod"] == client["attributes"]["pkce.code.challenge.method"] == "S256"
    assert config["disableNonce"] == "false" and config["prompt"] == "login"
    assert config["defaultScope"] == "openid email" and config["disableUserInfo"] == "true"
    assert not any(
        client[k]
        for k in (
            "directAccessGrantsEnabled",
            "serviceAccountsEnabled",
            "implicitFlowEnabled",
            "publicClient",
            "fullScopeAllowed",
            "optionalClientScopes",
        )
    )


def test_distinct_subjects_and_only_explicit_single_method_association(fixture):
    realm = fixture[0]
    upstream = M.configure(*fixture)
    local = {u["username"]: u for u in realm["users"]}
    external = {u["username"]: u for u in upstream["users"]}
    assert set(local) == {"local", "other", "locked"}
    assert set(external) == {"upstream", "twin", "minimal", "only"}
    assert len({u["id"] for u in (*local.values(), *external.values())}) == 7
    assert local["local"]["email"] == external["twin"]["email"]
    assert local["local"]["emailVerified"] and external["twin"]["emailVerified"]
    assert all("email" not in external[a] for a in ("minimal", "upstream"))
    assert not local["locked"].get("credentials")
    assert all("federatedIdentities" not in local[a] for a in ("local", "other"))
    assert local["locked"]["federatedIdentities"] == [
        {"identityProvider": "owned-oidc", "userId": external["only"]["id"], "userName": "only"}
    ]


def test_no_alternate_clients_or_cookie_first_login(fixture):
    realm = fixture[0]
    upstream = M.configure(*fixture)
    assert {f["alias"] for f in realm["authenticationFlows"]} == {
        realm["browserFlow"],
        realm["identityProviders"][0]["firstBrokerLoginFlowAlias"],
    }
    for r, auth in ((realm, "fincopilot-broker"), (upstream, "auth-username-password-form")):
        assert not r["registrationAllowed"] and not r["resetPasswordAllowed"]
        assert not r["loginWithEmailAllowed"] and not r["rememberMe"]
        assert {c["clientId"] for c in r["clients"] if c.get("enabled") is False} == {
            "account",
            "account-console",
            "admin-cli",
            "security-admin-console",
        }
        assert all(not action["enabled"] for action in r["requiredActions"])
        for flow in r["authenticationFlows"]:
            (execution,) = flow["authenticationExecutions"]
            assert execution["authenticator"] == auth and execution["requirement"] == "REQUIRED"


@pytest.mark.parametrize(
    "change",
    [
        "realm",
        "id",
        "instance",
        "client",
        "smtp",
        "idp",
        "duplicate",
        "secret",
        "actors",
        "nonce",
        "flow",
    ],
)
def test_rejects_unowned_or_ambiguous_configuration_before_mutation(fixture, change):
    realm, nonce, passwords, secret = fixture
    if change == "realm":
        realm["realm"] = "other"
    elif change == "id":
        realm["id"] = "old"
    elif change == "instance":
        realm["attributes"].clear()
    elif change == "client":
        realm["clients"].append({"clientId": "extra"})
    elif change == "smtp":
        realm["smtpServer"] = {"host": "other"}
    elif change == "idp":
        realm["identityProviders"] = [{"alias": "extra"}]
    elif change == "duplicate":
        passwords["local"] = passwords["other"]
    elif change == "secret":
        secret = passwords["other"]
    elif change == "actors":
        del passwords["minimal"]
    elif change == "nonce":
        nonce = "invalid"
    else:
        realm["authenticationFlows"] = [{"alias": "unexpected"}]
    before = deepcopy(realm)
    with pytest.raises(ValueError, match="Invalid owned broker fixture"):
        M.configure(realm, nonce, passwords, secret)
    assert realm == before
