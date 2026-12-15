"""Closed parent control for the isolated credential-revocation issuer."""

import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location(
    "issuer_restart", Path(__file__).resolve().parents[2] / "scripts/identity-issuer-restart.py"
)
restart = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(restart)


class Fixture:
    nonce = "d" * 32
    project = "fincopilot-p005-" + nonce[:12]
    container = "b" * 64
    _email_lifecycle = True
    lose_stop_reply = False
    restore_timestamp = "after"
    ids = container

    def __init__(self):
        self._guard = Mock()
        self.ownership = Mock()
        self.controls = []
        self.state = {"Status": "running", "Health": {"Status": "healthy"}, "StartedAt": "before"}
        prefix = "KC_SPI_EVENTS_LISTENER__FINCOPILOT_CREDENTIAL_REVOCATION__"
        self.item = {
            "Id": self.container,
            "Config": {
                "Image": "fincopilot-keycloak-revocation-test:dev",
                "Labels": {
                    "com.docker.compose.project": self.project,
                    "com.docker.compose.service": "keycloak",
                    "cv.fincopilot.test-run": self.nonce,
                    "cv.fincopilot.identity-policy": "owned-credential-revocation-v1",
                    "cv.fincopilot.issuer-version": "26.8.2",
                },
                "Env": [
                    prefix + "ENVIRONMENT=synthetic-owned",
                    prefix + "INSTANCE_ID=" + self.nonce,
                    prefix + "REALM_ID=fc-" + self.nonce,
                ],
            },
            "HostConfig": {"PortBindings": {}},
            "NetworkSettings": {"Networks": {self.project + "_private": {}}},
            "State": self.state,
        }

    def _docker(self, *args, timeout=None):
        if args[0] == "ps":
            return self.ids
        if args == ("container", "inspect", self.container):
            return json.dumps([self.item])
        self.controls.append(args)
        if args == ("stop", "--time", "20", self.container):
            self.state["Status"] = "exited"
            if self.lose_stop_reply:
                raise TimeoutError
        elif args == ("start", self.container):
            self.state.update(Status="running", StartedAt=self.restore_timestamp)
        else:
            raise AssertionError


class TestRestart(unittest.TestCase):
    def setUp(self):
        self.fixture = Fixture()
        self.probe = Mock()

    def denied(self):
        with self.assertRaises(restart.IssuerRestartError) as error:
            restart.restart_issuer(self.fixture, self.probe)
        self.assertNotIn("private", str(error.exception))

    def test_verified_outage_restarts_same_container_and_waits_for_health(self):
        f = self.fixture

        def probe():
            self.assertEqual(f.state["Status"], "exited")
            f.state["Health"]["Status"] = "starting"
            return "proof"

        with patch.object(
            restart.time, "sleep", lambda _: f.state["Health"].update(Status="healthy")
        ):
            self.assertEqual(restart.restart_issuer(f, probe), "proof")
        self.assertEqual(
            f.controls, [("stop", "--time", "20", f.container), ("start", f.container)]
        )
        self.assertEqual(f._guard.call_count, 2)
        f.ownership.assert_called_once()

    def test_unknown_or_ambiguous_container_rejected(self):
        for ids in ("", "a" * 12, "--help", Fixture.container + " " + "a" * 64):
            self.fixture.ids = ids
            self.denied()
        self.assertFalse(self.fixture.controls)
        self.probe.assert_not_called()

    def test_ownership_and_isolation_mismatches_never_stop(self):
        for path in (
            ("Id",),
            ("Config", "Labels", "com.docker.compose.service"),
            ("Config", "Labels", "com.docker.compose.project"),
            ("Config", "Labels", "cv.fincopilot.test-run"),
            ("Config", "Labels", "cv.fincopilot.identity-policy"),
            ("Config", "Image"),
            ("Config", "Env"),
            ("NetworkSettings", "Networks"),
            ("HostConfig", "PortBindings"),
            ("State", "Health", "Status"),
        ):
            with self.subTest(path=path):
                self.fixture = Fixture()
                target = self.fixture.item
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = "private"
                self.denied()
                self.assertFalse(self.fixture.controls)
        self.probe.assert_not_called()

    def test_other_projects_and_modes_refused_before_docker(self):
        self.fixture.project = "shared"
        self.denied()
        self.fixture.project = Fixture.project
        self.fixture._email_lifecycle = False
        self.denied()
        self.fixture._guard.assert_not_called()
        self.assertFalse(self.fixture.controls)

    def test_failed_probe_restores_and_redacts(self):
        self.probe.side_effect = ValueError("private")
        self.denied()
        self.assertEqual(self.fixture.state["StartedAt"], "after")
        self.assertEqual(self.fixture._guard.call_count, 2)

    def test_lost_stop_reply_still_restores(self):
        self.fixture.lose_stop_reply = True
        self.denied()
        self.probe.assert_not_called()
        self.assertEqual(self.fixture.state["StartedAt"], "after")

    def test_changed_identity_never_starts_replacement(self):
        self.probe.side_effect = lambda: self.fixture.item.update(Id="e" * 64)
        self.denied()
        self.assertEqual(len(self.fixture.controls), 1)

    def test_unchanged_start_time_refuses_proof(self):
        self.fixture.restore_timestamp = "before"
        self.denied()

    def test_recovery_timeout_refuses_proof(self):
        self.probe.side_effect = lambda: self.fixture.state["Health"].update(Status="starting")
        with patch.object(restart.time, "monotonic", side_effect=[0, 241]):
            self.denied()
        self.assertEqual(self.fixture.state["StartedAt"], "after")
