"""Parent-only outage and recovery of the nonce-owned P2-42 test issuer."""

import json
import re
import time


class IssuerRestartError(Exception):
    """Closed diagnostics only. Container metadata may contain credentials."""


def _require(condition):
    if not condition:
        raise IssuerRestartError("Owned test issuer state not verified")


def _inspect(harness, container):
    (item,) = json.loads(harness._docker("container", "inspect", container))
    config = item["Config"]
    labels = config["Labels"]
    prefix = "KC_SPI_EVENTS_LISTENER__FINCOPILOT_CREDENTIAL_REVOCATION__"
    env = config["Env"]
    _require(
        item["Id"] == container
        and labels["com.docker.compose.project"] == harness.project
        and labels["com.docker.compose.service"] == "keycloak"
        and labels["cv.fincopilot.test-run"] == harness.nonce
        and labels["cv.fincopilot.identity-policy"] == "owned-credential-revocation-v1"
        and labels["cv.fincopilot.issuer-version"] == "26.8.2"
        and config["Image"] == "fincopilot-keycloak-revocation-test:dev"
        and prefix + "ENVIRONMENT=synthetic-owned" in env
        and prefix + "INSTANCE_ID=" + harness.nonce in env
        and prefix + "REALM_ID=fc-" + harness.nonce in env
        and not item["HostConfig"]["PortBindings"]
        and set(item["NetworkSettings"]["Networks"]) == {harness.project + "_private"}
    )
    return item["State"]


def _ready(state):
    return state["Status"] == "running" and state["Health"]["Status"] == "healthy"


def _restore(harness, container, original):
    # A stop timeout may mean Docker stopped it but the client lost the reply.
    harness.ownership()
    state = _inspect(harness, container)
    if state["Status"] == "exited":
        harness._docker("start", container, timeout=30)
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline:
        state = _inspect(harness, container)
        _require(state["Status"] == "running")
        if _ready(state):
            _require(state["StartedAt"] and state["StartedAt"] != original)
            harness._guard()
            return
        time.sleep(2)
    raise IssuerRestartError("Owned test issuer failed to recover")


def restart_issuer(harness, check_outage):
    """Run a trusted no-argument probe while stopped. Return only after recovery."""
    try:
        _require(
            callable(check_outage)
            and harness._email_lifecycle is True
            and re.fullmatch("[a-f0-9]{32}", harness.nonce)
            and harness.project == "fincopilot-p005-" + harness.nonce[:12]
        )
        harness._guard()
        (container,) = harness._docker(
            "ps",
            "-aq",
            "--no-trunc",
            "--filter",
            "label=com.docker.compose.project=" + harness.project,
            "--filter",
            "label=com.docker.compose.service=keycloak",
        ).split()
        _require(re.fullmatch("[a-f0-9]{64}", container))
        state = _inspect(harness, container)
        original = state["StartedAt"]
        _require(_ready(state) and original)
        try:
            harness._docker("stop", "--time", "20", container, timeout=40)
            stopped = _inspect(harness, container)
            _require(stopped["Status"] == "exited" and stopped["StartedAt"] == original)
            result = check_outage()
            stopped = _inspect(harness, container)
            _require(stopped["Status"] == "exited" and stopped["StartedAt"] == original)
        finally:
            _restore(harness, container, original)
        return result
    except Exception:
        raise IssuerRestartError("Owned issuer restart or outage verification failed") from None
