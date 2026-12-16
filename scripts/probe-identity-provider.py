"""Owned L1 catalog probe. Read-only issuer requests; only closed metadata leaves memory."""

import json
import re
import sys
import urllib.parse
import urllib.request

from fincopilot_api.settings import load_settings


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Identity catalog redirects are unavailable")


def main():
    payload = json.loads(sys.stdin.read(4097))
    broker = payload.pop("owned_broker", False)
    assert type(broker) is bool
    social = payload.pop("social", None)
    assert social is None or (broker and social in ("google", "facebook", "apple"))
    assert set(payload) == {"instance_id", "password"}
    assert re.fullmatch(r"[a-f0-9]{32}", payload["instance_id"])
    assert re.fullmatch(r"[a-f0-9]{64}", payload["password"])
    settings = load_settings()
    assert settings.app_env == "development" and settings.data_mode == "synthetic"
    assert settings.instance_id == payload["instance_id"]
    assert settings.sandbox_social is (social is not None)
    base = "http://keycloak:8080"
    realm = "/admin/realms/fincopilot-dev"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def read(request):
        with opener.open(request, timeout=5) as response:
            raw = response.read(2_000_001)
        assert len(raw) <= 2_000_000
        return json.loads(raw)

    form = urllib.parse.urlencode(
        {
            "client_id": "admin-cli",
            "grant_type": "password",
            "username": "p238-owned-operator",
            "password": payload["password"],
        }
    ).encode()
    token = read(
        urllib.request.Request(base + "/realms/master/protocol/openid-connect/token", data=form)
    )["access_token"]

    def get(path):
        return read(
            urllib.request.Request(base + path, headers={"Authorization": "Bearer " + token})
        )

    info = get("/admin/serverinfo")
    current = get(realm)
    authenticators = get(realm + "/authentication/authenticator-providers")
    actions = get(realm + "/authentication/required-actions")
    configured = get(realm + "/identity-provider/instances")
    assert current["realm"] == "fincopilot-dev" and current["enabled"]
    assert info["systemInfo"]["version"] == "26.8.2"
    factories = {row["id"] for row in info["identityProviders"]}
    handlers = {row["id"] for row in authenticators}
    required = {row["alias"] for row in actions}
    assert {"google", "facebook", "oidc"} <= factories
    if broker:
        assert settings.sandbox_credential_revocation and not settings.sandbox_phone
        assert current["attributes"]["fincopilot.broker.instance"] == settings.instance_id
        assert current.get("browserFlow") == "owned-browser" and "fincopilot-broker" in handlers
        assert len(configured) == 1
        provider = configured[0]
        alias = "owned-" + (social or "oidc")
        factory = "fincopilot-" + social if social in ("facebook", "apple") else "oidc"
        assert provider["alias"] == alias and provider["providerId"] == factory
        if social:
            assert current["attributes"]["fincopilot.broker.alias"] == alias
            cfg = provider["config"]
            public = "http://localhost:18080/" + alias
            private = "http://social:8888/" + alias
            assert cfg["authorizationUrl"] == public + "/authorize"
            assert cfg["tokenUrl"] == private + "/token" and cfg["clientId"] == alias
            assert cfg["clientAuthMethod"] == "client_secret_basic" and cfg["pkceEnabled"] == "true"
            assert cfg["storeTokenInSession"] == "false"
            if social in ("google", "apple"):
                assert cfg["sendIdTokenOnLogout"] == "false"
                assert (
                    cfg["issuer"] == ("https://apple.invalid" if social == "apple" else public)
                    and cfg["jwksUrl"] == private + "/certs"
                )
                assert cfg["useJwksUrl"] == cfg["validateSignature"] == "true"
                assert cfg["disableNonce"] == "false" and cfg["disableUserInfo"] == "true"
                assert cfg["defaultScope"] == "openid email" and cfg["prompt"] == "login"
            else:
                assert cfg["defaultScope"] == "email" and "issuer" not in cfg
        assert provider["enabled"] is True and provider.get("storeToken", False) is False
        assert provider.get("trustEmail", False) is False
        assert provider["firstBrokerLoginFlowAlias"] == "owned-first-broker"
        if not social:
            assert provider["config"]["issuer"] == "http://localhost:18080/realms/owned-upstream"
            assert provider["config"]["validateSignature"] == "true"
        assert provider["config"]["pkceMethod"] == "S256"
        assert not any(a["alias"] == "idp_link" and a["enabled"] for a in actions)
    else:
        assert {"VERIFY_EMAIL", "UPDATE_PASSWORD"} <= required
    assert {
        "reset-credential-email",
        "reset-password",
        "auth-username-password-form",
    } <= handlers
    assert isinstance(configured, list) and (broker or not configured)
    expected_reset = (
        settings.sandbox_credential_revocation and not settings.sandbox_phone and not broker
    )
    if settings.sandbox_phone:
        assert current.get("browserFlow") == "owned-phone"
        assert "fincopilot-phone" in handlers
        assert current.get("registrationAllowed") is False
    assert type(expected_reset) is bool
    actual_reset = current.get("resetPasswordAllowed")
    assert not current.get("smtpServer") and actual_reset is expected_reset
    assert current.get("registrationEmailAsUsername", False) is False
    result = {
        "scope": "owned-L1-installed-catalog-only",
        "version": "26.8.2",
        "legacy_username_configuration_compatible": True,
        "normal_email_action_handler": True,
        "normal_password_reset_handler": True,
        "smtp_configured": False,
        "reset_password_enabled": actual_reset,
        "google_factory_present": "google" in factories,
        "facebook_factory_present": "facebook" in factories,
        "apple_factory_present": "apple" in factories,
        "phone_or_sms_verifier_catalogue_present": any(
            "phone" in name.lower() or "sms" in name.lower() for name in handlers
        ),
        "configured_external_identity_providers": 0,
        "actual_external_delivery_or_provider_login_verified": False,
    }
    if broker:
        result.update(
            owned_broker=True,
            legacy_username_configuration_compatible=False,
            normal_email_action_handler=False,
            normal_password_reset_handler=False,
        )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit(
            "Owned identity catalog probe failed; private diagnostics suppressed"
        ) from None
