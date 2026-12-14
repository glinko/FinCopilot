"""L0 real ADMIN_CLIENT execution with mocked issuer; no native mutation claims."""

import copy
import importlib.util
import io
import json
import sys
import urllib.request
from pathlib import Path
from uuid import uuid4

import pytest
from fincopilot_api import settings as settings_module

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "revocation_policy_harness", ROOT / "scripts/identity-capture-harness.py"
)
HARNESS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HARNESS)
FAULT = "fincopilot.capture.revocationFault"


def receipt(mode=None):
    return {
        "ok": True,
        "policy_version": "owned-credential-revocation-v1",
        "password_policy": "length(12)",
        "before_remove_faults": 0,
        "after_remove_faults": 0,
        "fault_mode": mode,
    }


@pytest.fixture
def issuer(settings, monkeypatch, capsys):
    configured = settings.model_copy(update={"sandbox_credential_revocation": True})
    realm_path = "/admin/realms/fincopilot-dev"
    client_id = str(uuid4())
    state = {
        "realm": {
            "id": "fc-" + settings.instance_id,
            "realm": "fincopilot-dev",
            "enabled": True,
            "attributes": {
                "fincopilot.capture.instance": settings.instance_id,
                "fixture.sentinel": "preserved",
            },
            "passwordPolicy": "length(12)",
        },
        "info": {
            "systemInfo": {"version": "26.8.2"},
            "providers": {
                "eventsListener": {
                    "providers": {
                        "fincopilot-credential-revocation": {
                            "operationalInfo": {
                                "policy_version": "owned-credential-revocation-v1",
                                "before_remove_faults": "0",
                                "after_remove_faults": "0",
                            }
                        }
                    }
                }
            },
        },
        "client": {
            "id": client_id,
            "clientId": "fincopilot-bff",
            "enabled": True,
            "protocol": "openid-connect",
            "publicClient": False,
            "standardFlowEnabled": True,
            "fullScopeAllowed": False,
            "directAccessGrantsEnabled": False,
            "serviceAccountsEnabled": False,
            "implicitFlowEnabled": False,
            "clientAuthenticatorType": "client-secret",
            "redirectUris": ["http://localhost:13000/api/auth/callback"],
            "attributes": {"pkce.code.challenge.method": "S256"},
            "defaultClientScopes": ["basic", "email"],
            "optionalClientScopes": [],
            "protocolMappers": [
                {
                    "protocol": "openid-connect",
                    "protocolMapper": "oidc-audience-mapper",
                    "config": {
                        "included.client.audience": value,
                        "access.token.claim": "true",
                        "introspection.token.claim": "true",
                    },
                }
                for value in ("fincopilot-api", "fincopilot-bff")
            ],
        },
        "puts": [],
        "requests": [],
        "fail_after_put": False,
    }

    class Response:
        def __init__(self, value):
            self.raw = json.dumps(value).encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, maximum):
            return self.raw[:maximum]

    class Opener:
        def open(self, request, timeout):
            assert timeout == 5 and request.full_url.startswith("http://keycloak:8080/")
            path = request.full_url.removeprefix("http://keycloak:8080")
            state["requests"].append((request.get_method(), path))
            if path == "/realms/master/protocol/openid-connect/token":
                return Response({"access_token": "private-policy-unit-token"})
            assert request.get_header("Authorization") == "Bearer private-policy-unit-token"
            if path == realm_path:
                if request.get_method() == "PUT":
                    state["realm"] = json.loads(request.data)
                    state["puts"].append(copy.deepcopy(state["realm"]))
                    return Response(None)
                if state["fail_after_put"] and state["puts"]:
                    raise OSError("private-policy-canary")
                return Response(state["realm"])
            if path == realm_path + "/authentication/required-actions/VERIFY_EMAIL":
                return Response({"config": {}})
            if path == "/admin/serverinfo":
                return Response(state["info"])
            if path == realm_path + "/clients?clientId=fincopilot-bff":
                return Response([{"id": client_id, "clientId": "fincopilot-bff"}])
            assert path == realm_path + "/clients/" + client_id
            return Response(state["client"])

    def build(proxy, redirect):
        assert proxy.proxies == {} and isinstance(redirect, urllib.request.HTTPRedirectHandler)
        with pytest.raises(ValueError):
            redirect.redirect_request(None, None, None, None, None, None)
        return Opener()

    monkeypatch.setattr(settings_module, "load_settings", lambda: configured)
    monkeypatch.setattr(urllib.request, "build_opener", build)

    def run(mode):
        monkeypatch.setattr(
            sys,
            "stdin",
            io.StringIO(
                json.dumps(
                    {
                        "op": "revocation_policy",
                        "instance_id": settings.instance_id,
                        "password": "7" * 64,
                        "mode": mode,
                    }
                )
            ),
        )
        exec(compile(HARNESS.ADMIN_CLIENT, "<owned-admin-L0>", "exec"), {})
        output = capsys.readouterr()
        assert (
            output.err == ""
            and "7" * 64 not in output.out
            and settings.instance_id not in output.out
            and "private-policy-unit-token" not in output.out
        )
        return json.loads(output.out)

    return state, run


def test_actual_admin_observe_arm_off_readback_is_closed_and_deletes_attribute(issuer):
    state, run = issuer
    assert run("observe") == receipt()
    assert state["puts"] == []
    assert run("before_remove") == receipt("before_remove")
    assert state["realm"]["attributes"][FAULT].endswith(":before_remove")
    assert run("off") == receipt()
    assert FAULT not in state["realm"]["attributes"]
    assert state["realm"]["attributes"]["fixture.sentinel"] == "preserved"
    assert run("after_remove") == receipt("after_remove")
    assert run("off") == receipt() and len(state["puts"]) == 4


def test_actual_admin_will_not_overwrite_an_already_active_fault(issuer):
    state, run = issuer
    run("before_remove")
    with pytest.raises(SystemExit):
        run("after_remove")
    assert len(state["puts"]) == 1


@pytest.mark.parametrize(
    "negative",
    [
        "settings",
        "realm_id",
        "realm_name",
        "nonce",
        "password",
        "spi_missing",
        "policy_version",
        "bad_counter",
        "counter_bound",
        "offline",
        "grant",
        "audience",
        "pkce",
        "foreign_fault",
        "literal_off",
    ],
)
def test_actual_admin_preflight_fails_closed_before_mutation(
    issuer, settings, monkeypatch, negative
):
    state, run = issuer
    if negative == "settings":
        monkeypatch.setattr(settings_module, "load_settings", lambda: settings)
    elif negative == "realm_id":
        state["realm"]["id"] = "fc-" + "f" * 32
    elif negative == "realm_name":
        state["realm"]["realm"] = "foreign"
    elif negative == "nonce":
        state["realm"]["attributes"]["fincopilot.capture.instance"] = "f" * 32
    elif negative == "password":
        state["realm"]["passwordPolicy"] = ""
    elif negative == "spi_missing":
        state["info"]["providers"]["eventsListener"]["providers"] = {}
    elif negative == "policy_version":
        state["info"]["providers"]["eventsListener"]["providers"][
            "fincopilot-credential-revocation"
        ]["operationalInfo"]["policy_version"] = "wrong"
    elif negative == "bad_counter":
        state["info"]["providers"]["eventsListener"]["providers"][
            "fincopilot-credential-revocation"
        ]["operationalInfo"]["before_remove_faults"] = True
    elif negative == "counter_bound":
        state["info"]["providers"]["eventsListener"]["providers"][
            "fincopilot-credential-revocation"
        ]["operationalInfo"]["after_remove_faults"] = "33"
    elif negative == "offline":
        state["client"]["optionalClientScopes"] = ["offline_access"]
    elif negative == "grant":
        state["client"]["directAccessGrantsEnabled"] = True
    elif negative == "audience":
        state["client"]["protocolMappers"].pop()
    elif negative == "pkce":
        state["client"]["attributes"]["pkce.code.challenge.method"] = "plain"
    else:
        state["realm"]["attributes"][FAULT] = (
            "off" if negative == "literal_off" else "f" * 32 + ":before_remove"
        )
    with pytest.raises(SystemExit, match="^Owned capture issuer operation unavailable$"):
        run("before_remove")
    assert state["puts"] == []
    if negative == "settings":
        assert state["requests"] == []


def harness(tmp_path, admin):
    result = HARNESS.CaptureHarness(
        root=ROOT,
        private=tmp_path,
        project="fincopilot-p005-" + "a" * 12,
        nonce="a" * 32,
        image_id="sha256:" + "b" * 64,
        fingerprint="c" * 64,
        values={},
        compose_file=tmp_path / "compose.json",
        env_file=tmp_path / "env",
        docker=lambda *args, **kwargs: pytest.fail("No native resources in L0"),
        ownership=lambda: None,
        email_lifecycle=True,
    )
    result._admin = admin
    return result


def test_one_fault_and_eight_total_attempts_reserve_cleanup_even_after_budget(tmp_path):
    calls = []
    value = harness(
        tmp_path, lambda op, mode: calls.append(mode) or receipt(None if mode == "off" else mode)
    )
    for _ in range(3):
        value._revocation_policy("before_remove")
        value._revocation_policy("off")
    value._revocation_policy("after_remove")
    with pytest.raises(HARNESS.CaptureHarnessError):
        value._revocation_policy("before_remove")
    with pytest.raises(HARNESS.CaptureHarnessError):
        value._revocation_policy("off")
    value._disarm_policy()
    assert calls[-1] == "off" and len(calls) == value._policy_mutations == 8
    assert value._policy_cleanup_verified and value._policy_mode is None
    value._disarm_policy()
    assert len(calls) == 8


def test_unknown_arm_result_denies_retries_but_finally_disarms_once(tmp_path):
    calls = []

    def admin(op, mode):
        calls.append(mode)
        if len(calls) == 1:
            raise RuntimeError("private-result-unknown")
        return receipt()

    value = harness(tmp_path, admin)
    with pytest.raises(HARNESS.CaptureHarnessError):
        value._revocation_policy("before_remove")
    for mode in ("off", "before_remove", "after_remove"):
        with pytest.raises(HARNESS.CaptureHarnessError):
            value._revocation_policy(mode)
    value._disarm_policy()
    assert (
        calls == ["before_remove", "off"]
        and value._policy_cleanup_verified
        and not value._policy_unknown
    )


def test_capture_failure_still_disarms_and_does_not_become_successful_cleanup(tmp_path):
    calls = []
    value = harness(tmp_path, lambda op, mode: calls.append(mode) or receipt())
    value._started = True
    value._finish_capture = lambda: (_ for _ in ()).throw(RuntimeError("Closed capture failure"))
    with pytest.raises(HARNESS.CaptureHarnessError):
        value.finish()
    assert calls == ["off"] and value._policy_cleanup_verified and value.cleanup_verified is False


def test_policy_command_is_lifecycle_only_and_no_unknown_mode_or_parameters_are_accepted():
    command = {"op": "revocation_policy", "mode": "observe"}
    assert HARNESS.validate_command(command, email_lifecycle=True) == command
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.validate_command(command)
    for extra in (
        {"mode": "normal"},
        {"mode": []},
        {"mode": None},
        {"realm": "foreign"},
        {"nonce": "private"},
    ):
        with pytest.raises(HARNESS.CaptureHarnessError):
            HARNESS.validate_command({**command, **extra}, email_lifecycle=True)


@pytest.mark.parametrize(
    "change",
    [
        {"before_remove_faults": True},
        {"after_remove_faults": 33},
        {"fault_mode": "off"},
        {"fault_mode": []},
        {"password_policy": ""},
        {"nonce": "private"},
    ],
)
def test_closed_receipt_never_coerces_or_exports_extra_values(change):
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.revocation_policy_receipt({**receipt(), **change})
