"""Deterministic private custody/cleanup tests; no provider requests or services."""

import builtins
import importlib.util
import io
import json
import os
import stat
import tempfile
import unittest
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

import httpx2 as httpx

SPEC = importlib.util.spec_from_file_location(
    "quiltt_hosted_fixture",
    Path(__file__).resolve().parents[2] / "scripts" / "quiltt-hosted-fixture.py",
)
H = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(H)
PARENT_SPEC = importlib.util.spec_from_file_location(
    "quiltt_hosted_cleanup_parent",
    Path(__file__).resolve().parents[2] / "scripts" / "verify-tenant-identity.py",
)
PARENT = importlib.util.module_from_spec(PARENT_SPEC)
PARENT_SPEC.loader.exec_module(PARENT)


def intake():
    return {
        "api_key": "synthetic-private-key-only",
        "environment_id": "env_synthetic",
        "connector_id": "syntheticconnector",
        "expected_connectivity_origin": "PLAID",
        "environment": "sandbox",
        "api_version": "2026-04-01",
    }


def memory_fixture():
    binding = {
        name: str(uuid4())
        for name in (
            "tenant_id",
            "configuration_id",
            "actor_id",
            "workspace_id",
        )
    }
    metadata = {
        "version": 1,
        "nonce": "a" * 32,
        "source_revision": "b" * 40,
        "phase": "armed",
        "binding": binding,
        "profile": None,
        "delete_attempted": False,
    }
    fixture = H.HostedFixture(Path("/private/synthetic"), metadata)
    fixture._save = Mock()
    return fixture


def projection(fixture, remote_id="p_synthetic"):
    return {
        **fixture._metadata["binding"],
        "context_id": str(uuid4()),
        "request_id": str(uuid4()),
        "remote_uuid": str(uuid4()),
        "remote_id": remote_id,
    }


class Response(io.BytesIO):
    def __init__(self, value=None, status=200, raw=None):
        super().__init__(raw if raw is not None else json.dumps(value).encode())
        self.status = status
        self.headers = {"Quiltt-Version": "2026-04-01"}


class HostedParentCleanupTests(unittest.TestCase):
    def control(self, remaining, *, stopped=False, exec_error=False):
        fixture = memory_fixture()
        fixture.record_profile(projection(fixture))
        # A prior request was uncertain: only read-only 404 reconciliation is allowed.
        fixture._metadata["delete_attempted"] = True
        events, counts = [], iter(remaining)
        port = Mock()
        port.verify_environment.side_effect = lambda: events.append("verify_environment")
        port.get.side_effect = lambda _identity: events.append("profile_get") or (404, None)
        state = {"stopped": stopped}

        def compose(*args, **_kwargs):
            if args[0] == "exec":
                events.append("escrow_exec")
                if state["stopped"] or exec_error:
                    raise RuntimeError("private-escrow-diagnostic")
            if args[0] == "stop" and args[-1] == "api":
                state["stopped"] = True
                events.append("stop_api")
            return "ok"

        config_id = fixture._metadata["binding"]["configuration_id"]
        control = PARENT.HostedControl(
            fixture,
            SimpleNamespace(ProfileCleanupPort=lambda *_: port),
            compose,
            Mock(),
            fixture.nonce,
            str(uuid4()),
            config_id,
        )
        control.configuration = {
            "tenant_id": fixture._metadata["binding"]["tenant_id"],
            "provider": {"api_key": "synthetic-private-key-only"},
            "environment_id": "env_synthetic",
        }
        control.imports = SimpleNamespace(revoke=lambda: events.append("worker_revoke"))
        control.projection = Mock(return_value=[fixture._metadata["profile"]])
        expected_query = (
            "SELECT to_jsonb(count(*)) FROM app.sandbox_connector_sessions s JOIN app.sandbox_connector_attempts a ON a.id=s.attempt_id WHERE a.configuration_id='"
            + config_id
            + "' AND (s.cleanup_outcome IS NULL OR s.ciphertext IS NOT NULL);"
        )
        queries = []

        def database(statement):
            if statement.startswith("UPDATE app.provider_configurations "):
                self.assertIn("WHERE id='" + config_id + "' AND status<>'revoked'", statement)
                events.append("configuration_revoke")
                return True
            self.assertEqual(statement, expected_query)
            queries.append(statement)
            events.append("count_after_stop" if state["stopped"] else "count_before_stop")
            value = next(counts)
            if isinstance(value, Exception):
                raise value
            return value

        control.db = Mock(side_effect=database)
        return control, fixture, port, events, queries

    def test_resolved_escrow_with_stopped_api_reconciles_prior_unknown_delete_read_only(self):
        control, fixture, port, events, queries = self.control([0, 0], stopped=True)
        self.assertEqual(control.cleanup(), {"phase": "cleanup_complete", "cleanup": "clean"})
        self.assertTrue(fixture.teardown_safe)
        self.assertNotIn("escrow_exec", events)
        port.get.assert_called_once_with(fixture._metadata["profile"]["remote_uuid"])
        port.delete.assert_not_called()
        self.assertEqual(len(queries), 2)
        self.assertLess(events.index("worker_revoke"), events.index("stop_api"))
        self.assertLess(events.index("stop_api"), events.index("profile_get"))
        control.ownership.assert_called_once()

    def test_three_unresolved_drain_passes_still_stop_api_and_never_delete_profile(self):
        control, fixture, port, events, queries = self.control([2, 2, 2, 2, 2])
        with patch.object(PARENT.time, "sleep"):
            self.assertEqual(control.cleanup(), {"phase": "cleanup_pending", "cleanup": "pending"})
        self.assertEqual(events.count("escrow_exec"), 3)
        self.assertEqual(len(queries), 5)
        self.assertEqual(events[-1], "count_after_stop")
        self.assertFalse(fixture.teardown_safe)
        self.assertEqual(port.mock_calls, [])

    def test_new_escrow_observed_after_api_stop_prevents_any_remote_reconciliation(self):
        control, fixture, port, events, queries = self.control([0, 1])
        self.assertEqual(control.cleanup(), {"phase": "cleanup_pending", "cleanup": "pending"})
        self.assertNotIn("escrow_exec", events)
        self.assertEqual(events[-2:], ["stop_api", "count_after_stop"])
        self.assertEqual(len(queries), 2)
        self.assertEqual(port.mock_calls, [])
        self.assertFalse(fixture.teardown_safe)

    def test_unknown_or_invalid_pre_or_post_stop_count_never_authorizes_remote_cleanup(self):
        for counts in (
            [True, 0],
            [None, 0],
            [-1, 0],
            [RuntimeError("private"), 0],
            [0, True],
            [0, None],
            [0, RuntimeError("private")],
        ):
            with self.subTest(kind=type(counts[0]).__name__):
                control, fixture, port, events, _ = self.control(counts)
                self.assertEqual(
                    control.cleanup(), {"phase": "cleanup_pending", "cleanup": "pending"}
                )
                self.assertIn("stop_api", events)
                self.assertEqual(port.mock_calls, [])
                self.assertFalse(fixture.teardown_safe)

    def test_successful_bounded_drain_rechecks_exact_owned_predicate_after_stop(self):
        control, fixture, port, events, queries = self.control([2, 1, 0, 0])
        with patch.object(PARENT.time, "sleep"):
            self.assertEqual(control.cleanup(), {"phase": "cleanup_complete", "cleanup": "clean"})
        self.assertEqual(events.count("escrow_exec"), 2)
        self.assertEqual(len(queries), 4)
        self.assertLess(events.index("stop_api"), events.index("count_after_stop"))
        self.assertLess(events.index("count_after_stop"), events.index("verify_environment"))
        port.delete.assert_not_called()
        self.assertTrue(fixture.teardown_safe)

    def test_uncertain_drain_cannot_become_remote_cleanup_even_when_stop_count_is_zero(self):
        control, fixture, port, events, _ = self.control([1, 0], exec_error=True)
        self.assertEqual(control.cleanup(), {"phase": "cleanup_pending", "cleanup": "pending"})
        self.assertEqual(events.count("escrow_exec"), 1)
        self.assertEqual(events[-2:], ["stop_api", "count_after_stop"])
        self.assertEqual(port.mock_calls, [])
        self.assertFalse(fixture.teardown_safe)


class HostedCustodyTests(unittest.TestCase):
    def test_legacy_intake_without_review_allows_only_sandbox_plaid(self):
        self.assertEqual(H.intake(intake()), intake())
        for name, value in (
            ("environment", "production"),
            ("expected_connectivity_origin", "MOCK"),
            ("expected_connectivity_origin", "MX"),
            ("expected_connectivity_origin", "FINICITY"),
            ("api_version", "future"),
            ("connector_id", "../foreign"),
            ("environment_id", "other"),
            ("api_key", "secret\nheader"),
        ):
            with self.subTest(name=name), self.assertRaises(H.FixtureFailure):
                H.intake({**intake(), name: value})
        for value in ({}, {**intake(), "profile": "foreign"}, []):
            with self.assertRaises(H.FixtureFailure):
                H.intake(value)

    def test_duplicate_json_and_uuid_injection_denied(self):
        with self.assertRaises(H.FixtureFailure):
            json.loads('{"api_key":"a","api_key":"b"}', object_pairs_hook=H.unique_object)
        for value in ("../foreign", "https://foreign.invalid/", None, 42, True):
            with self.subTest(value=value), self.assertRaises(H.FixtureFailure):
                H.uuid_text(value)

    def test_repr_has_no_private_values(self):
        fixture = memory_fixture()
        port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic", opener=Mock())
        self.assertEqual(repr(fixture), "HostedFixture(sandbox, private)")
        self.assertEqual(repr(port), "ProfileCleanupPort(sandbox, private)")

    def test_arm_fence_is_persisted_before_any_profile(self):
        fixture = memory_fixture()
        fixture._metadata["phase"] = "configured"
        fixture._metadata["binding"].update(actor_id=None, workspace_id=None)
        self.assertTrue(fixture.teardown_safe)
        actor, workspace = uuid4(), uuid4()
        fixture.arm(actor, workspace)
        self.assertFalse(fixture.teardown_safe)
        self.assertIsNone(fixture._metadata["profile"])
        fixture._save.assert_called_once()
        with self.assertRaises(H.FixtureFailure):
            fixture.arm(actor, workspace)

    def test_exact_owned_binding_and_single_profile_only(self):
        fixture = memory_fixture()
        value = projection(fixture)
        for field in fixture._metadata["binding"]:
            with self.subTest(field=field), self.assertRaises(H.FixtureFailure):
                fixture.record_profile({**value, field: str(uuid4())})
        fixture.record_profile(value)
        fixture.record_profile(value)
        self.assertEqual(fixture._metadata["profile"], value)
        for field in ("remote_uuid", "context_id", "request_id"):
            with self.subTest(field=field), self.assertRaises(H.FixtureFailure):
                fixture.record_profile({**value, field: str(uuid4())})
        with self.assertRaises(H.FixtureFailure):
            fixture.record_profile({**value, "unexpected": True})

    def test_nullable_remote_id_can_only_be_reconciled_once(self):
        fixture = memory_fixture()
        value = projection(fixture, None)
        fixture.record_profile(value)
        fixture.record_profile({**value, "remote_id": "p_confirmed"})
        for identifier in (None, "p_foreign"):
            with self.assertRaises(H.FixtureFailure):
                fixture.record_profile({**value, "remote_id": identifier})

    def test_no_profile_record_is_not_remote_absence_proof(self):
        fixture = memory_fixture()
        port = Mock()
        self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "pending")
        self.assertFalse(fixture.teardown_safe)
        port.assert_not_called()
        self.assertEqual(
            fixture.cleanup(port, sessions_revoked=True, no_profile_confirmed=True), "clean"
        )
        self.assertTrue(fixture.teardown_safe)

    def test_sessions_must_be_confirmed_before_remote_profile_deletion(self):
        fixture = memory_fixture()
        fixture.record_profile(projection(fixture))
        port = Mock()
        self.assertEqual(fixture.cleanup(port, sessions_revoked=False), "pending")
        self.assertEqual(port.mock_calls, [])
        self.assertFalse(fixture.teardown_safe)
        for value in (None, 1, "true"):
            with self.assertRaises(H.FixtureFailure):
                fixture.cleanup(port, sessions_revoked=value)

    def test_one_delete_claim_committed_before_request_then_absence_confirmed(self):
        fixture = memory_fixture()
        value = projection(fixture)
        fixture.record_profile(value)
        port = Mock()
        port.get.side_effect = [(200, "p_synthetic"), (404, None)]

        def delete(identity):
            self.assertEqual(identity, value["remote_uuid"])
            self.assertTrue(fixture._metadata["delete_attempted"])
            self.assertGreaterEqual(fixture._save.call_count, 2)
            return 204

        port.delete.side_effect = delete
        self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "clean")
        self.assertTrue(fixture.teardown_safe)
        port.verify_environment.assert_called_once()
        port.delete.assert_called_once_with(value["remote_uuid"])
        self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "clean")
        port.delete.assert_called_once()

    def test_unknown_delete_retains_fence_and_never_retries_mutation(self):
        fixture = memory_fixture()
        fixture.record_profile(projection(fixture))
        port = Mock()
        port.get.return_value = (200, "p_synthetic")
        port.delete.side_effect = RuntimeError("private token and provider payload")
        self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "pending")
        self.assertFalse(fixture.teardown_safe)
        self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "pending")
        port.delete.assert_called_once()
        port.get.return_value = (404, None)
        self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "clean")
        port.delete.assert_called_once()

    def test_uncertain_create_can_reconcile_only_exact_committed_uuid(self):
        fixture = memory_fixture()
        value = projection(fixture, None)
        fixture.record_profile(value)
        port = Mock()
        port.get.side_effect = [(200, "p_reconciled"), (404, None)]
        port.delete.return_value = 204
        self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "clean")
        self.assertEqual(fixture._metadata["profile"]["remote_id"], "p_reconciled")
        port.delete.assert_called_once_with(value["remote_uuid"])

    def test_unknown_creation_404_cannot_clear_retained_intent(self):
        fixture = memory_fixture()
        value = projection(fixture, None)
        fixture.record_profile(value)
        port = Mock()
        port.get.return_value = (404, None)
        self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "pending")
        self.assertFalse(fixture.teardown_safe)
        self.assertEqual(fixture._metadata["profile"], value)
        self.assertFalse(fixture._metadata["delete_attempted"])
        port.delete.assert_not_called()

    def test_410_is_not_documented_profile_absence_evidence(self):
        for identifier in (None, "p_synthetic"):
            fixture = memory_fixture()
            fixture.record_profile(projection(fixture, identifier))
            port = Mock()
            port.get.return_value = (410, None)
            self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "pending")
            self.assertFalse(fixture.teardown_safe)
            port.delete.assert_not_called()
        fixture = memory_fixture()
        fixture.record_profile(projection(fixture))
        port = Mock()
        port.get.side_effect = [(200, "p_synthetic"), (410, None)]
        port.delete.return_value = 204
        self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "pending")
        self.assertFalse(fixture.teardown_safe)

    def test_foreign_metadata_environment_error_or_unknown_status_never_deletes(self):
        for result in ((200, "p_foreign"), (401, None), (302, None), (500, None)):
            fixture = memory_fixture()
            fixture.record_profile(projection(fixture))
            port = Mock()
            port.get.return_value = result
            self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "pending")
            self.assertFalse(fixture.teardown_safe)
            port.delete.assert_not_called()
        port = Mock()
        port.verify_environment.side_effect = H.FixtureFailure("closed")
        self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "pending")
        port.get.assert_not_called()

    def test_native_file_custody_is_exclusive_and_restart_retains_fence(self):
        for origin, reference in (
            ("PLAID", "owned_plaid"),
            ("MX", "p230_mx"),
            ("FINICITY", "p230_finicity"),
        ):
            with self.subTest(origin=origin):
                self._verify_native_restart(origin, reference)

    def _verify_native_restart(self, origin, reference):
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            parent.chmod(0o700)
            if os.name != "posix":
                with self.assertRaises(H.FixtureFailure):
                    H.HostedFixture.create(parent, "a" * 32, "b" * 40)
                return
            fixture = H.HostedFixture.create(parent, "a" * 32, "b" * 40)
            self.assertEqual(stat.S_IMODE(fixture.directory.stat().st_mode), 0o700)
            with self.assertRaises(FileExistsError):
                H.HostedFixture.create(parent, "a" * 32, "b" * 40)
            value = intake()
            value["expected_connectivity_origin"] = origin
            if origin != "PLAID":
                value["extended_history"] = {"MX": False, "FINICITY": False}
                value["reviewed_sandbox"] = {
                    "origin": origin,
                    "connector_id": value["connector_id"],
                    "environment_id": value["environment_id"],
                    "schema_sha256": H.SCHEMA_SHA256,
                    "dashboard_rechecked": True,
                    "rights_confirmed": True,
                    "no_charge_confirmed": True,
                    "mx_enrichment": False,
                }
            H.write_private(fixture.intake_path, value)
            self.assertEqual(fixture.planned_origin(), origin)
            # A fake ownership transfer permits an unprivileged deterministic
            # test; actual native lstat/mode validation remains enabled below.
            real_lstat = Path.lstat

            def descriptor_owner(path):
                info = real_lstat(path)
                if path == fixture.descriptor_path:
                    values = list(info)
                    values[4] = 10001
                    return os.stat_result(values)
                return info

            with patch.object(Path, "lstat", descriptor_owner):
                path = fixture.configure(uuid4(), uuid4(), reference, lambda path: None)
            self.assertEqual(path, fixture.descriptor_path)
            self.assertFalse(fixture.intake_path.exists())
            config = fixture.operator_configuration()
            self.assertEqual(config["provider"]["expected_connectivity_origin"], origin)
            self.assertEqual(
                len({config["vault_key"], config["cleanup_key"], intake()["api_key"]}), 3
            )
            fixture.arm(uuid4(), uuid4())
            fixture.record_profile(projection(fixture, None))
            port = Mock()
            port.get.return_value = (404, None)
            self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "pending")
            resumed = H.HostedFixture.open(fixture.directory, "b" * 40)
            self.assertEqual(resumed.operator_configuration(), config)
            self.assertFalse(resumed.teardown_safe)
            self.assertEqual(resumed._metadata, fixture._metadata)
            self.assertEqual(resumed.cleanup(port, sessions_revoked=True), "pending")
            port.delete.assert_not_called()
            with self.assertRaises(H.FixtureFailure):
                H.HostedFixture.open(fixture.directory, "c" * 40)
            self.assertTrue(fixture.postgres_data_path.is_relative_to(fixture.directory))
            self.assertEqual(stat.S_IMODE(fixture.operator_path.stat().st_mode), 0o600)

    def test_native_symlink_hardlink_public_mode_and_corruption_denied(self):
        if os.name != "posix":
            with self.assertRaises(H.FixtureFailure):
                H.private_directory(Path.cwd())
            return
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            parent.chmod(0o700)
            fixture = H.HostedFixture.create(parent, "a" * 32, "b" * 40)
            alias = parent / "alias"
            alias.symlink_to(fixture.directory, target_is_directory=True)
            with self.assertRaises(H.FixtureFailure):
                H.HostedFixture.open(alias)
            path = fixture.directory / "example.private.json"
            H.write_private(path, {"private": True})
            path.chmod(0o644)
            with self.assertRaises(H.FixtureFailure):
                H.read_private(path)
            path.chmod(0o600)
            os.link(path, fixture.directory / "second-link")
            with self.assertRaises(H.FixtureFailure):
                H.read_private(path)
            state = fixture.directory / "state.private.json"
            state.write_text('{"private-token":', encoding="utf-8")
            with self.assertRaises(H.FixtureFailure) as caught:
                H.HostedFixture.open(fixture.directory)
            self.assertNotIn("private-token", str(caught.exception))


class HostedCleanupTransportTests(unittest.TestCase):
    def test_exact_fixed_host_get_delete_and_environment_proof(self):
        identity = str(uuid4())
        responses = [
            Response(
                {
                    "apiVersion": "2026-04-01",
                    "environment": {"id": "env_synthetic", "mode": "SANDBOX"},
                }
            ),
            Response({"uuid": identity, "id": "p_synthetic"}),
            Response(status=204),
        ]
        opener = Mock()
        opener.open.side_effect = responses
        port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic", opener=opener)
        port.verify_environment()
        self.assertEqual(port.get(identity), (200, "p_synthetic"))
        self.assertEqual(port.delete(identity), 204)
        calls = opener.open.call_args_list
        self.assertEqual(
            [call.args[0].full_url for call in calls],
            [
                "https://auth.quiltt.io/v1/introspect/api_key",
                "https://api.quiltt.io/v1/profiles/" + identity,
                "https://api.quiltt.io/v1/profiles/" + identity,
            ],
        )
        self.assertEqual([call.args[0].method for call in calls], ["POST", "GET", "DELETE"])
        self.assertTrue(all(call.kwargs == {"timeout": 12} for call in calls))
        self.assertTrue(all(response.closed for response in responses))

    def test_transport_rejects_foreign_malformed_oversized_and_duplicate_bodies(self):
        identity = str(uuid4())
        values = [
            Response({"uuid": str(uuid4()), "id": "p_foreign"}),
            Response({"uuid": identity, "id": "foreign"}),
            Response(raw=b"private" * 3000),
            Response(raw=b"not-json"),
            Response(
                raw=(
                    '{"uuid":"' + identity + '","uuid":"' + identity + '","id":"p_synthetic"}'
                ).encode()
            ),
        ]
        for response in values:
            opener = Mock()
            opener.open.return_value = response
            port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic", opener=opener)
            with self.assertRaises(H.FixtureFailure) as caught:
                port.get(identity)
            self.assertEqual(str(caught.exception), "Hosted cleanup unavailable")
            self.assertTrue(response.closed)

    def test_error_body_never_read_no_proxy_and_redirects_refused(self):
        class ForbiddenBody(io.BytesIO):
            def read(self, *args):
                raise AssertionError("Error body must not be read")

        body = ForbiddenBody(b"private-provider-payload")
        opener = Mock()
        opener.open.side_effect = urllib.error.HTTPError("private-url", 404, "private", {}, body)
        port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic", opener=opener)
        self.assertEqual(port.get(uuid4()), (404, None))
        self.assertTrue(body.closed)
        # The new default has actual transport checks below; caller-supplied
        # urllib openers and their unread HTTPError bodies stay compatible.

    def default_transport(self, respond):
        original = httpx.Client
        clients = []
        requests = []

        def dispatch(request):
            requests.append(request)
            return respond(request)

        def construct(**kwargs):
            self.assertEqual(
                kwargs,
                {"timeout": 12, "trust_env": False, "follow_redirects": False, "verify": True},
            )
            client = original(transport=httpx.MockTransport(dispatch), **kwargs)
            clients.append(client)
            return client

        return patch.object(httpx, "Client", side_effect=construct), clients, requests

    def test_default_construction_and_custody_import_do_not_import_network_dependency(self):
        original = builtins.__import__

        def unavailable(name, *args, **kwargs):
            if name == "httpx2":
                raise AssertionError("Private intake must not import a network dependency")
            return original(name, *args, **kwargs)

        with patch.object(builtins, "__import__", side_effect=unavailable):
            spec = importlib.util.spec_from_file_location("stdlib_only_custody", SPEC.origin)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.assertEqual(module.intake(intake()), intake())
            port = module.ProfileCleanupPort(intake()["api_key"], "env_synthetic")
            self.assertEqual(repr(port), "ProfileCleanupPort(sandbox, private)")

    def test_default_httpx_wire_uses_fixed_hosts_version_and_closes_each_client(self):
        identity = str(uuid4())

        def respond(request):
            if request.method == "POST":
                return httpx.Response(
                    200,
                    json={
                        "apiVersion": "2026-04-01",
                        "environment": {"id": "env_synthetic", "mode": "SANDBOX"},
                    },
                    headers={"Quiltt-Version": "2026-04-01"},
                )
            if request.method == "GET":
                return httpx.Response(
                    200,
                    json={"uuid": identity, "id": "p_synthetic"},
                    headers={"Quiltt-Version": "2026-04-01"},
                )
            return httpx.Response(204, headers={"Quiltt-Version": "2026-04-01"})

        context, clients, requests = self.default_transport(respond)
        with context:
            port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic")
            port.verify_environment()
            self.assertEqual(port.get(identity), (200, "p_synthetic"))
            self.assertEqual(port.delete(identity), 204)
        self.assertEqual(
            [(r.method, str(r.url)) for r in requests],
            [
                ("POST", "https://auth.quiltt.io/v1/introspect/api_key"),
                ("GET", "https://api.quiltt.io/v1/profiles/" + identity),
                ("DELETE", "https://api.quiltt.io/v1/profiles/" + identity),
            ],
        )
        self.assertEqual(len(clients), 3)
        self.assertTrue(all(client.is_closed for client in clients))
        for request in requests:
            self.assertEqual(request.headers["authorization"], "Bearer " + intake()["api_key"])
            self.assertEqual(request.headers["Quiltt-Version"], "2026-04-01")
            self.assertEqual(request.headers["accept"], "application/json")
            self.assertFalse(request.url.query)

    def test_default_redirect_and_403_preserve_status_without_reading_error_body(self):
        class ForbiddenBody(httpx.SyncByteStream):
            closed = False

            def __iter__(self):
                raise AssertionError("Error body must not be read")

            def close(self):
                self.closed = True

        for status in (301, 302, 307, 403, 404, 429, 500):
            with self.subTest(status=status):
                body = ForbiddenBody()
                context, clients, requests = self.default_transport(
                    lambda request: httpx.Response(
                        status,
                        stream=body,
                        headers={"location": "https://foreign.invalid/private"},
                    )
                )
                with context:
                    port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic")
                    self.assertEqual(port.get(uuid4()), (status, None))
                self.assertEqual(len(requests), 1)
                self.assertTrue(body.closed and clients[0].is_closed)

    def test_default_environment_error_is_closed_and_never_read(self):
        class ForbiddenBody(httpx.SyncByteStream):
            closed = False

            def __iter__(self):
                raise AssertionError("Private response body must not be read")

            def close(self):
                self.closed = True

        body = ForbiddenBody()
        context, clients, requests = self.default_transport(
            lambda request: httpx.Response(403, stream=body)
        )
        with context:
            port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic")
            with self.assertRaises(H.FixtureFailure) as caught:
                port.verify_environment()
        self.assertEqual(str(caught.exception), "Hosted cleanup unavailable")
        self.assertEqual(len(requests), 1)
        self.assertTrue(body.closed and clients[0].is_closed)

    def test_default_body_bound_stops_stream_and_exact_limit_remains_valid(self):
        class Body(httpx.SyncByteStream):
            chunks = 0
            closed = False

            def __iter__(self):
                for chunk in (b" " * (H.LIMIT + 1), b"must-not-read"):
                    self.chunks += 1
                    yield chunk

            def close(self):
                self.closed = True

        body = Body()
        context, clients, _ = self.default_transport(
            lambda request: httpx.Response(
                200, stream=body, headers={"Quiltt-Version": "2026-04-01"}
            )
        )
        with context:
            port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic")
            with self.assertRaises(H.FixtureFailure):
                port.get(uuid4())
        self.assertEqual(body.chunks, 1)
        self.assertTrue(body.closed and clients[0].is_closed)
        identity = str(uuid4())
        raw = json.dumps({"uuid": identity, "id": "p_synthetic"}).encode()
        raw += b" " * (H.LIMIT - len(raw))
        context, clients, _ = self.default_transport(
            lambda request: httpx.Response(
                200, content=raw, headers={"Quiltt-Version": "2026-04-01"}
            )
        )
        with context:
            port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic")
            self.assertEqual(port.get(identity), (200, "p_synthetic"))
        self.assertTrue(clients[0].is_closed)

    def test_default_connection_failure_closes_client_and_has_no_raw_error(self):
        def fail(request):
            raise httpx.ConnectError("synthetic-private-token-marker")

        context, clients, requests = self.default_transport(fail)
        with context:
            port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic")
            with self.assertRaises(H.FixtureFailure) as caught:
                port.get(uuid4())
        self.assertEqual(str(caught.exception), "Hosted cleanup unavailable")
        self.assertIsNone(caught.exception.__cause__)
        self.assertEqual(len(requests), 1)
        self.assertTrue(clients[0].is_closed)

    def test_default_transport_preserves_response_version_fence(self):
        identity = str(uuid4())
        for version in (None, "future"):
            with self.subTest(version=version):
                context, clients, requests = self.default_transport(
                    lambda request: httpx.Response(
                        200,
                        json={"uuid": identity, "id": "p_synthetic"},
                        headers={} if version is None else {"Quiltt-Version": version},
                    )
                )
                with context:
                    port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic")
                    with self.assertRaises(H.FixtureFailure):
                        port.get(identity)
                self.assertTrue(clients[0].is_closed)
                self.assertEqual(len(requests), 1)

    def test_default_adapter_rejects_arbitrary_hosts_queries_and_methods_before_client(self):
        for method, url in (
            ("GET", "http://api.quiltt.io/v1/profiles/" + str(uuid4())),
            ("GET", "https://foreign.invalid/v1/profiles/" + str(uuid4())),
            ("POST", "https://api.quiltt.io/v1/profiles/" + str(uuid4())),
            ("GET", "https://api.quiltt.io/v1/profiles/" + str(uuid4()) + "?next=foreign"),
            ("GET", "https://api.quiltt.io/v1/profiles/" + str(uuid4()) + "#private"),
        ):
            with self.subTest(method=method, url=url), patch.object(httpx, "Client") as client:
                request = H.urllib.request.Request(url, method=method)
                with self.assertRaises(H.FixtureFailure):
                    H.HttpxOpener().open(request, timeout=12)
                client.assert_not_called()

    def test_production_or_wrong_environment_cannot_authorize_cleanup(self):
        for environment in (
            {"id": "env_synthetic", "mode": "PRODUCTION"},
            {"id": "env_foreign", "mode": "SANDBOX"},
        ):
            opener = Mock()
            opener.open.return_value = Response(
                {"apiVersion": "2026-04-01", "environment": environment}
            )
            port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic", opener=opener)
            with self.assertRaises(H.FixtureFailure):
                port.verify_environment()

    def test_api_response_version_fence_is_preserved(self):
        identity = str(uuid4())
        for version in (None, "future"):
            response = Response({"uuid": identity, "id": "p_synthetic"})
            response.headers = {} if version is None else {"Quiltt-Version": version}
            opener = Mock()
            opener.open.return_value = response
            port = H.ProfileCleanupPort(intake()["api_key"], "env_synthetic", opener=opener)
            with self.assertRaises(H.FixtureFailure):
                port.get(identity)
            self.assertTrue(response.closed)


if __name__ == "__main__":
    unittest.main()
