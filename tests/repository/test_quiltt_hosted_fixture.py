"""Deterministic private custody/cleanup tests; no provider requests or services."""

import importlib.util
import io
import json
import os
import stat
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import uuid4

SPEC = importlib.util.spec_from_file_location(
    "quiltt_hosted_fixture",
    Path(__file__).resolve().parents[2] / "scripts" / "quiltt-hosted-fixture.py",
)
H = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(H)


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


class HostedCustodyTests(unittest.TestCase):
    def test_intake_is_closed_sandbox_plaid_only(self):
        self.assertEqual(H.intake(intake()), intake())
        for name, value in (
            ("environment", "production"),
            ("expected_connectivity_origin", "MOCK"),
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
            H.write_private(fixture.intake_path, intake())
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
                path = fixture.configure(uuid4(), uuid4(), "owned_plaid", lambda path: None)
            self.assertEqual(path, fixture.descriptor_path)
            self.assertFalse(fixture.intake_path.exists())
            config = fixture.operator_configuration()
            self.assertEqual(config["provider"]["expected_connectivity_origin"], "PLAID")
            self.assertEqual(
                len({config["vault_key"], config["cleanup_key"], intake()["api_key"]}), 3
            )
            fixture.arm(uuid4(), uuid4())
            fixture.record_profile(projection(fixture, None))
            port = Mock()
            port.get.return_value = (404, None)
            self.assertEqual(fixture.cleanup(port, sessions_revoked=True), "pending")
            resumed = H.HostedFixture.open(fixture.directory, "b" * 40)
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
        with patch.object(H.urllib.request, "build_opener") as build:
            H.ProfileCleanupPort(intake()["api_key"], "env_synthetic")
        handlers = build.call_args.args
        self.assertEqual(handlers[0].proxies, {})
        self.assertIsInstance(handlers[1], H.NoRedirect)
        self.assertIsNone(
            handlers[1].redirect_request(None, None, 302, None, None, "https://foreign.invalid")
        )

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
