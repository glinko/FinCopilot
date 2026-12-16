"""Construct a single private, two-realm OIDC fixture for Keycloak 26.8.2."""

import re
from copy import deepcopy
from uuid import uuid4

PRIMARY = "fincopilot-dev"
UPSTREAM = "owned-upstream"
ALIAS = "owned-oidc"
CLIENT = "owned-broker"
PUBLIC = "http://localhost:18080/realms/"
CALLBACK = PUBLIC + PRIMARY + "/broker/" + ALIAS + "/endpoint"
BACKCHANNEL = "http://keycloak:8080/realms/" + UPSTREAM + "/protocol/openid-connect/"
ACTORS = {"local", "other", "upstream", "twin", "minimal", "only"}


def _flow(alias, authenticator):
    return {
        "alias": alias,
        "providerId": "basic-flow",
        "topLevel": True,
        "builtIn": False,
        "authenticationExecutions": [
            {
                "authenticator": authenticator,
                "authenticatorFlow": False,
                "requirement": "REQUIRED",
                "priority": 10,
                "userSetupAllowed": False,
            }
        ],
    }


def _user(name, passwords):
    account = {"id": str(uuid4()), "username": name, "enabled": True}
    if name in passwords:
        account["credentials"] = [
            {"type": "password", "value": passwords[name], "temporary": False}
        ]
    if name in {"local", "twin"}:
        account.update(email="same@owned.invalid", emailVerified=True)
    return account


def _restrict(realm):
    # Explicit disabled entries prevent the importer creating alternate
    # public clients, password grants or an account-management console.
    for name in ("account", "account-console", "admin-cli", "security-admin-console"):
        realm["clients"].append(
            {
                "clientId": name,
                "enabled": False,
                "standardFlowEnabled": False,
                "directAccessGrantsEnabled": False,
                "implicitFlowEnabled": False,
                "serviceAccountsEnabled": False,
                "fullScopeAllowed": False,
                "defaultClientScopes": [],
                "optionalClientScopes": [],
            }
        )
    realm.update(
        registrationAllowed=False,
        resetPasswordAllowed=False,
        loginWithEmailAllowed=False,
        registrationEmailAsUsername=False,
        verifyEmail=False,
        rememberMe=False,
        eventsEnabled=False,
        adminEventsEnabled=False,
        adminEventsDetailsEnabled=False,
        requiredActions=[
            {
                "alias": "idp_link",
                "providerId": "idp_link",
                "name": "Link identity provider",
                "enabled": False,
                "defaultAction": False,
                "priority": 100,
            }
        ],
    )


def configure(realm, nonce, passwords, client_secret):
    """Return the private upstream and bind only the intended disposable issuer."""
    if not (
        isinstance(nonce, str)
        and re.fullmatch("[0-9a-f]{32}", nonce)
        and realm.get("realm") == PRIMARY
        and realm.get("id") == "fc-" + nonce
        and realm.get("attributes", {}).get("fincopilot.capture.instance") == nonce
        and not realm.get("identityProviders")
        and not realm.get("authenticationFlows")
        and not realm.get("smtpServer")
        and [c.get("clientId") for c in realm["clients"]] == ["fincopilot-api", "fincopilot-bff"]
        and set(passwords) == ACTORS
        and all(isinstance(v, str) and 12 <= len(v) <= 128 for v in passwords.values())
        and isinstance(client_secret, str)
        and re.fullmatch("[0-9a-f]{64}", client_secret)
        and len({client_secret, *passwords.values()}) == len(ACTORS) + 1
        and client_secret != realm["clients"][1].get("secret")
    ):
        raise ValueError("Invalid owned broker fixture")
    users = {name: _user(name, passwords) for name in (*sorted(ACTORS), "locked")}
    users["locked"]["federatedIdentities"] = [
        {"identityProvider": ALIAS, "userId": users["only"]["id"], "userName": "only"}
    ]
    upstream = {
        "id": "up-" + nonce,
        "realm": UPSTREAM,
        "enabled": True,
        "displayName": "Synthetic upstream",
        "sslRequired": "none",
        "bruteForceProtected": True,
        "attributes": {"fincopilot.broker.instance": nonce},
        "browserFlow": "owned-upstream-browser",
        "authenticationFlows": [_flow("owned-upstream-browser", "auth-username-password-form")],
        "users": [users[k] for k in ("upstream", "twin", "minimal", "only")],
        "clients": [
            {
                "clientId": CLIENT,
                "enabled": True,
                "protocol": "openid-connect",
                "publicClient": False,
                "clientAuthenticatorType": "client-secret",
                "secret": client_secret,
                "standardFlowEnabled": True,
                "directAccessGrantsEnabled": False,
                "implicitFlowEnabled": False,
                "serviceAccountsEnabled": False,
                "fullScopeAllowed": False,
                "consentRequired": False,
                "redirectUris": [CALLBACK],
                "webOrigins": [],
                "attributes": {"pkce.code.challenge.method": "S256", "use.refresh.tokens": "false"},
                "defaultClientScopes": ["basic", "email"],
                "optionalClientScopes": [],
            }
        ],
    }
    _restrict(upstream)
    primary = deepcopy(realm)
    _restrict(primary)
    primary["attributes"]["fincopilot.broker.instance"] = nonce
    primary.update(
        users=[users[k] for k in ("local", "other", "locked")],
        browserFlow="owned-browser",
        authenticationFlows=[
            _flow("owned-browser", "fincopilot-broker"),
            _flow("owned-first-broker", "fincopilot-broker"),
        ],
        identityProviders=[
            {
                "alias": ALIAS,
                "providerId": "oidc",
                "enabled": True,
                "trustEmail": False,
                "linkOnly": False,
                "storeToken": False,
                "addReadTokenRoleOnCreate": False,
                "firstBrokerLoginFlowAlias": "owned-first-broker",
                "config": {
                    "clientId": CLIENT,
                    "clientSecret": client_secret,
                    "clientAuthMethod": "client_secret_basic",
                    "issuer": PUBLIC + UPSTREAM,
                    "authorizationUrl": PUBLIC + UPSTREAM + "/protocol/openid-connect/auth",
                    "tokenUrl": BACKCHANNEL + "token",
                    "jwksUrl": BACKCHANNEL + "certs",
                    "validateSignature": "true",
                    "useJwksUrl": "true",
                    "disableNonce": "false",
                    "disableUserInfo": "true",
                    "defaultScope": "openid email",
                    "pkceEnabled": "true",
                    "pkceMethod": "S256",
                    "prompt": "login",
                    "syncMode": "IMPORT",
                },
            }
        ],
    )
    realm.update(primary)
    return upstream
