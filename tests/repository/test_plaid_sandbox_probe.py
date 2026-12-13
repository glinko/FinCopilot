import importlib.util
import io
import json
import tempfile
import unittest
import urllib.error
import warnings
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location(
    "plaid_probe", Path(__file__).resolve().parents[2] / "scripts/probe-plaid-sandbox.py"
)
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


class Client:
    def __init__(self, fail_accounts=False, cleanup_failure=False, removed_code="ITEM_NOT_FOUND"):
        self.paths = []
        self.fail_accounts, self.cleanup_failure, self.removed_code = (
            fail_accounts,
            cleanup_failure,
            removed_code,
        )
        self.removed = False

    def post(self, path, payload):
        self.paths.append(path)
        if path == "/sandbox/public_token/create":
            return {"public_token": "synthetic-opaque-public"}
        if path == "/item/public_token/exchange":
            return {"access_token": "synthetic-opaque-access"}
        if path == "/accounts/get":
            if self.removed:
                raise P.ProbeFailure(self.removed_code)
            if self.fail_accounts:
                raise P.ProbeFailure("PRODUCT_NOT_READY")
            return {"accounts": [{"balances": {"current": Decimal("0.10"), "available": None}}]}
        if path == "/transactions/sync":
            return {
                "added": [{"amount": Decimal("0.10")}],
                "modified": [],
                "removed": [],
                "has_more": False,
                "next_cursor": "synthetic-opaque-cursor",
            }
        if path == "/item/remove":
            if self.cleanup_failure:
                raise P.ProbeFailure("TRANSPORT_ERROR")
            self.removed = True
        return {}


class IsolatedCleanupHold(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.hold_path = Path(directory.name) / "synthetic-cleanup-hold.private.json"
        guard = patch.object(P, "CLEANUP_HOLD_PATH", self.hold_path)
        guard.start()
        self.addCleanup(guard.stop)


class PlaidSandboxSafety(IsolatedCleanupHold):
    def test_no_external_path_or_credential_override_can_send_a_request(self):
        client = P.Sandbox("synthetic-client", "synthetic-secret")

        class Forbidden:
            def open(self, *args, **kwargs):
                raise AssertionError("Unsafe request reached network")

        client._opener = Forbidden()
        for path, payload in [
            ("https://production.plaid.com/accounts/get", {}),
            ("/accounts/get?private=x", {}),
            ("/accounts/get", {"secret": "override"}),
        ]:
            with self.assertRaisesRegex(P.ProbeFailure, "^UNSAFE_REQUEST$"):
                client.post(path, payload)

    def test_provider_messages_and_identifiers_are_not_reflected(self):
        client = P.Sandbox("synthetic-client", "synthetic-secret")

        class Broken:
            def open(self, *args, **kwargs):
                raise urllib.error.HTTPError(
                    "synthetic-private-url",
                    400,
                    "synthetic-secret",
                    {},
                    io.BytesIO(
                        json.dumps(
                            {
                                "error_code": "PRIVATE-ACCOUNT",
                                "error_message": "synthetic-secret",
                                "request_id": "synthetic-private-id",
                            }
                        ).encode()
                    ),
                )

        client._opener = Broken()
        with self.assertRaises(P.ProbeFailure) as error:
            client.post("/accounts/get", {})
        self.assertEqual(str(error.exception), "PROBE_FAILED")
        self.assertNotIn("synthetic-secret", repr(client) + str(error.exception))
        self.assertTrue(error.exception.__suppress_context__)
        self.assertEqual(str(P.ProbeFailure({"error_message": "synthetic-secret"})), "PROBE_FAILED")

    def test_response_numbers_are_decimal_and_target_is_only_sandbox(self):
        seen = []

        class Response(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.close()

        class Opener:
            def open(self, request, timeout):
                seen.append((request.full_url, request.headers, timeout))
                return Response(b'{"amount":0.10}')

        client = P.Sandbox("synthetic-client", "synthetic-secret")
        client._opener = Opener()
        result = client.post("/accounts/get", {})
        self.assertIsInstance(result["amount"], Decimal)
        self.assertEqual(result["amount"], Decimal("0.10"))
        self.assertEqual(seen[0][0], "https://sandbox.plaid.com/accounts/get")
        self.assertEqual(seen[0][1]["Plaid-version"], "2020-09-14")

    def test_removal_is_attempted_after_read_failure_without_hiding_primary_error(self):
        client = Client(fail_accounts=True)
        result = P.probe(client)
        self.assertFalse(result["passed"])
        self.assertEqual(result["error_code"], "PRODUCT_NOT_READY")
        self.assertEqual(result["cleanup"], "removed")
        self.assertTrue(result["removed_token_rejected"])
        self.assertIn("/item/remove", client.paths)
        self.assertNotIn("synthetic-opaque", json.dumps(result))

    def test_unknown_balances_stay_unknown_and_removed_item_is_verified(self):
        result = P.probe(Client())
        self.assertTrue(result["passed"])
        self.assertEqual(result["unknown_balance_fields"], 2)
        self.assertEqual(result["removed_error_code"], "ITEM_NOT_FOUND")
        self.assertNotIn("synthetic-opaque", json.dumps(result))

    def test_cleanup_failure_or_unrelated_post_removal_error_cannot_pass(self):
        self.assertFalse(P.probe(Client(cleanup_failure=True))["passed"])
        self.assertEqual(P.probe(Client(cleanup_failure=True))["cleanup"], "failed")
        self.assertFalse(P.probe(Client(removed_code="RATE_LIMIT_EXCEEDED"))["passed"])

    def test_sync_mutation_discards_partial_pages_and_restarts_original_cursor(self):
        calls = []

        class Mutating:
            def post(self, path, payload):
                calls.append(payload["cursor"])
                if len(calls) == 2:
                    raise P.ProbeFailure("TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION")
                return {
                    "added": [{"amount": Decimal("1"), "id": "old" if len(calls) == 1 else "new"}],
                    "modified": [],
                    "removed": [],
                    "has_more": len(calls) == 1,
                    "next_cursor": "synthetic-next",
                }

        added, _, _, pages = P.sync(Mutating(), "synthetic-token", sleep=lambda seconds: None)
        self.assertEqual(calls, ["", "synthetic-next", ""])
        self.assertEqual([row["id"] for row in added], ["new"])
        self.assertEqual(pages, 1)

    def test_pagination_has_a_hard_limit(self):
        class Endless:
            def post(self, path, payload):
                return {
                    "added": [],
                    "modified": [],
                    "removed": [],
                    "has_more": True,
                    "next_cursor": "next",
                }

        with self.assertRaisesRegex(P.ProbeFailure, "^PAGE_LIMIT$"):
            P.sync(Endless(), "synthetic-token", sleep=lambda seconds: None)

    def test_ambiguous_create_or_exchange_never_claims_cleanup_is_unnecessary(self):
        for failure in ["create_transport", "create_response", "exchange_transport"]:
            with self.subTest(failure=failure):

                class Ambiguous(Client):
                    def post(self, path, payload):
                        if path == "/sandbox/public_token/create" and failure.startswith("create_"):
                            self.paths.append(path)
                            if failure == "create_transport":
                                raise P.ProbeFailure("TRANSPORT_ERROR")
                            return {}
                        if (
                            path == "/item/public_token/exchange"
                            and failure == "exchange_transport"
                        ):
                            self.paths.append(path)
                            raise P.ProbeFailure("TRANSPORT_ERROR")
                        return super().post(path, payload)

                client = Ambiguous()
                result = P.probe(client)
                self.assertFalse(result["passed"])
                self.assertEqual(result["cleanup"], "unknown_no_access_token")
                self.assertEqual(client.paths.count("/sandbox/public_token/create"), 1)
                self.assertLessEqual(client.paths.count("/item/public_token/exchange"), 1)
                self.assertNotIn("/item/remove", client.paths)
                self.assertNotIn("synthetic-opaque", json.dumps(result))

    def test_failure_before_creation_does_not_invent_an_owned_item(self):
        class Rejected(Client):
            def post(self, path, payload):
                self.paths.append(path)
                raise P.ProbeFailure("INVALID_API_KEYS")

        client = Rejected()
        result = P.probe(client)
        self.assertFalse(result["passed"])
        self.assertEqual(result["cleanup"], "not_needed")
        self.assertEqual(client.paths, ["/institutions/get_by_id"])

    def test_noninteractive_input_fails_before_secret_prompt_or_network(self):
        output = io.StringIO()
        with (
            patch.object(P.sys, "argv", ["probe", "--synthetic-disposable"]),
            patch.object(P.sys, "stdin", SimpleNamespace(isatty=lambda: False)),
            patch.object(P.getpass, "getpass") as prompt,
            patch.object(P, "Sandbox") as sandbox,
            redirect_stdout(output),
        ):
            self.assertEqual(P.main(), 1)
        prompt.assert_not_called()
        sandbox.assert_not_called()
        self.assertFalse(json.loads(output.getvalue())["passed"])

    def test_echo_fallback_warning_at_either_prompt_cannot_reach_network_or_output(self):
        for warning_prompt in [1, 2]:
            with self.subTest(warning_prompt=warning_prompt):
                calls, output, errors = [], io.StringIO(), io.StringIO()

                def getpass(prompt):
                    calls.append(True)
                    if len(calls) == warning_prompt:
                        warnings.warn("synthetic-private-echo-fallback", P.getpass.GetPassWarning)
                    return "synthetic-private-credential"

                with (
                    patch.object(P.sys, "argv", ["probe", "--synthetic-disposable"]),
                    patch.object(P.sys, "stdin", SimpleNamespace(isatty=lambda: True)),
                    patch.object(P.getpass, "getpass", side_effect=getpass),
                    patch.object(P, "Sandbox") as sandbox,
                    redirect_stdout(output),
                    redirect_stderr(errors),
                ):
                    self.assertEqual(P.main(), 1)
                sandbox.assert_not_called()
                self.assertEqual(len(calls), warning_prompt)
                self.assertFalse(json.loads(output.getvalue())["passed"])
                self.assertNotIn("synthetic-private", output.getvalue() + errors.getvalue())

    def test_oversized_success_response_is_rejected_and_closed(self):
        response = io.BytesIO(b'{"ok":true}' + b" " * 4_194_304)
        client = P.Sandbox("synthetic-client", "synthetic-secret")
        client._opener = Mock(open=Mock(return_value=response))
        with self.assertRaisesRegex(P.ProbeFailure, "^INVALID_RESPONSE$"):
            client.post("/accounts/get", {})
        self.assertTrue(response.closed)

    def test_http_error_body_bound_detects_truncation_before_classifying_removed_item(self):
        prefix = b'{"error_code":"ITEM_NOT_FOUND"}'
        for extra, expected in [
            (b"", "ITEM_NOT_FOUND"),
            (b"private-trailing-content", "INVALID_RESPONSE"),
        ]:
            with self.subTest(oversized=bool(extra)):
                response = io.BytesIO(prefix.ljust(65536, b" ") + extra)
                client = P.Sandbox("synthetic-client", "synthetic-secret")
                client._opener = Mock(
                    open=Mock(
                        side_effect=urllib.error.HTTPError(
                            "synthetic-private-url", 400, "synthetic-private-message", {}, response
                        )
                    )
                )
                with self.assertRaises(P.ProbeFailure) as error:
                    client.post("/accounts/get", {})
                self.assertEqual(str(error.exception), expected)
                self.assertTrue(response.closed)
                self.assertTrue(error.exception.__suppress_context__)

    def test_malformed_error_bodies_are_closed_without_reflecting_private_content(self):
        for body in [b"private-non-json", b"[]", b"null"]:
            with self.subTest(body_type=type(body).__name__):
                response = io.BytesIO(body)
                client = P.Sandbox("synthetic-client", "synthetic-secret")
                client._opener = Mock(
                    open=Mock(
                        side_effect=urllib.error.HTTPError(
                            "synthetic-private-url", 400, "synthetic-private-message", {}, response
                        )
                    )
                )
                with self.assertRaisesRegex(P.ProbeFailure, "^PROBE_FAILED$"):
                    client.post("/accounts/get", {})
                self.assertTrue(response.closed)


class PlaidCustodySafety(IsolatedCleanupHold):
    def setUp(self):
        super().setUp()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "synthetic.private.json"
        self.outer = {
            "schema_version": 1,
            "provider": "plaid",
            "environment": "sandbox",
            "protection": "Windows DPAPI CurrentUser",
            "protected_payload": "01" * 32,
        }
        self.inner = {
            "PLAID_CLIENT_ID": "synthetic-private-client",
            "PLAID_ENV": "sandbox",
            "PLAID_SECRET": "synthetic-private-secret",
        }

    def save(self, value=None):
        self.path.write_text(json.dumps(self.outer if value is None else value), encoding="utf-8")

    def denied(self, decrypt):
        with self.assertRaisesRegex(P.ProbeFailure, "^UNSAFE_REQUEST$") as error:
            P.load_credentials(self.path, decrypt=decrypt)
        self.assertTrue(error.exception.__suppress_context__)
        self.assertNotIn("synthetic-private", str(error.exception))

    def test_both_supported_plaintext_encodings_use_hex_ciphertext_and_return_only_pair(self):
        for encoding in ["utf-8", "utf-16-le"]:
            with self.subTest(encoding=encoding):
                self.save()
                decrypt = Mock(return_value=json.dumps(self.inner).encode(encoding))
                before = self.path.read_bytes()
                self.assertEqual(
                    P.load_credentials(self.path, decrypt=decrypt),
                    (self.inner["PLAID_CLIENT_ID"], self.inner["PLAID_SECRET"]),
                )
                decrypt.assert_called_once_with(b"\x01" * 32)
                self.assertEqual(self.path.read_bytes(), before)

    def test_metadata_and_hex_fail_closed_before_decryption(self):
        changes = [
            {"schema_version": True},
            {"schema_version": 2},
            {"provider": "other"},
            {"environment": "production"},
            {"protection": "Windows DPAPI LocalMachine"},
            {"unknown": "synthetic-private-detail"},
            {"protected_payload": ""},
            {"protected_payload": "a"},
            {"protected_payload": "nothex"},
            {"protected_payload": "01 02"},
            {"protected_payload": 123},
        ]
        for change in changes:
            with self.subTest(field=next(iter(change))):
                self.save({**self.outer, **change})
                decrypt = Mock()
                self.denied(decrypt)
                decrypt.assert_not_called()

    def test_duplicate_nonfinite_malformed_or_missing_outer_fields_never_decrypt(self):
        valid = json.dumps(self.outer)
        values = [
            valid.replace('"schema_version": 1', '"schema_version": 1, "schema_version": 1'),
            valid.replace('"schema_version": 1', '"schema_version": NaN'),
            "[]",
            "null",
            "synthetic-private-broken-json",
            json.dumps({key: value for key, value in self.outer.items() if key != "provider"}),
        ]
        for raw in values:
            with self.subTest(case=values.index(raw)):
                self.path.write_text(raw, encoding="utf-8")
                decrypt = Mock()
                self.denied(decrypt)
                decrypt.assert_not_called()

    def test_plaintext_exact_fields_environment_and_string_bounds_are_enforced(self):
        self.save()
        changes = [
            {"PLAID_ENV": "production"},
            {"unknown": "synthetic-private-detail"},
            {"PLAID_SECRET": None},
            {"PLAID_SECRET": True},
            {"PLAID_SECRET": ""},
            {"PLAID_SECRET": "x" * 257},
            {"PLAID_CLIENT_ID": "x" * 129},
            {"PLAID_SECRET": "synthetic-private\nsecret"},
            {"PLAID_CLIENT_ID": "\u2603"},
        ]
        for change in changes:
            with self.subTest(field=next(iter(change))):
                decrypt = Mock(return_value=json.dumps({**self.inner, **change}).encode())
                self.denied(decrypt)

    def test_duplicate_nonfinite_missing_or_nonobject_plaintext_is_rejected(self):
        self.save()
        valid = json.dumps(self.inner)
        values = [
            valid.replace(
                '"PLAID_ENV": "sandbox"', '"PLAID_ENV": "sandbox", "PLAID_ENV": "sandbox"'
            ),
            valid.replace('"PLAID_SECRET": "synthetic-private-secret"', '"PLAID_SECRET": Infinity'),
            json.dumps({"PLAID_ENV": "sandbox", "PLAID_CLIENT_ID": "synthetic-private-client"}),
            "[]",
            "null",
            "synthetic-private-broken-json",
        ]
        for raw in values:
            with self.subTest(case=values.index(raw)):
                self.denied(Mock(return_value=raw.encode()))

    def test_missing_oversized_nonregular_or_linked_file_is_rejected_before_decryption(self):
        decrypt = Mock()
        self.denied(decrypt)
        self.path.write_bytes(b"x" * 16385)
        self.denied(decrypt)
        self.path.unlink()
        self.path.mkdir()
        self.denied(decrypt)
        self.path.rmdir()
        self.save()
        with (
            patch.object(P.Path, "is_symlink", return_value=True),
            patch.object(P.os, "open") as opened,
        ):
            self.denied(decrypt)
            opened.assert_not_called()
        decrypt.assert_not_called()

    def test_replaced_open_file_cannot_be_decrypted(self):
        self.save()
        original = self.path.stat()
        decrypt = Mock()
        with patch.object(
            P.os,
            "fstat",
            return_value=SimpleNamespace(
                st_dev=original.st_dev, st_ino=original.st_ino + 1, st_mode=original.st_mode
            ),
        ):
            self.denied(decrypt)
        decrypt.assert_not_called()

    def test_foreign_user_or_invalid_decryption_is_minimized_without_output(self):
        self.save()
        for decrypt in [
            Mock(side_effect=RuntimeError("synthetic-private-user-failure")),
            Mock(return_value="synthetic-private-not-bytes"),
            Mock(return_value=b""),
            Mock(return_value=b"x" * 16385),
            Mock(return_value=b"\xff"),
        ]:
            output, errors = io.StringIO(), io.StringIO()
            with redirect_stdout(output), redirect_stderr(errors):
                self.denied(decrypt)
            self.assertEqual(output.getvalue() + errors.getvalue(), "")

    def test_default_decrypt_reuses_only_fixed_sibling_current_user_primitive(self):
        primitive = Mock(return_value=b"synthetic-private-clear")
        module = SimpleNamespace(protect=primitive)
        loader = Mock()
        definition = SimpleNamespace(loader=loader)
        with (
            patch.object(
                P.importlib.util, "spec_from_file_location", return_value=definition
            ) as located,
            patch.object(P.importlib.util, "module_from_spec", return_value=module),
        ):
            self.assertEqual(
                P._decrypt_current_user(b"synthetic-cipher"), b"synthetic-private-clear"
            )
        self.assertEqual(
            located.call_args.args[1], Path(P.__file__).with_name("probe-quiltt-sandbox.py")
        )
        loader.exec_module.assert_called_once_with(module)
        primitive.assert_called_once_with(b"synthetic-cipher", encrypt=False)

    def test_local_mode_needs_no_tty_and_emits_no_credentials(self):
        output, errors = io.StringIO(), io.StringIO()
        with (
            patch.object(P.sys, "argv", ["probe", "--synthetic-disposable", "--use-local"]),
            patch.object(P.sys, "stdin", SimpleNamespace(isatty=lambda: False)),
            patch.object(P.getpass, "getpass") as prompt,
            patch.object(
                P,
                "load_credentials",
                return_value=("synthetic-private-client", "synthetic-private-secret"),
            ),
            patch.object(P, "Sandbox") as sandbox,
            patch.object(P, "probe", return_value={"passed": True, "cleanup": "removed"}),
            redirect_stdout(output),
            redirect_stderr(errors),
        ):
            self.assertEqual(P.main(), 0)
        prompt.assert_not_called()
        sandbox.assert_called_once_with("synthetic-private-client", "synthetic-private-secret")
        self.assertNotIn("synthetic-private", output.getvalue() + errors.getvalue())

    def test_local_custody_failure_cannot_prompt_or_send_network_request(self):
        output = io.StringIO()
        with (
            patch.object(P.sys, "argv", ["probe", "--use-local", "--synthetic-disposable"]),
            patch.object(P.getpass, "getpass") as prompt,
            patch.object(
                P, "load_credentials", side_effect=RuntimeError("synthetic-private-custody-failure")
            ),
            patch.object(P, "Sandbox") as sandbox,
            redirect_stdout(output),
        ):
            self.assertEqual(P.main(), 1)
        prompt.assert_not_called()
        sandbox.assert_not_called()
        result = json.loads(output.getvalue())
        self.assertEqual(result["error_code"], "PROBE_FAILED")
        self.assertFalse(result["passed"])
        self.assertNotIn("synthetic-private", output.getvalue())

    def test_unapproved_cli_paths_or_local_mode_without_explicit_mutation_flag_are_refused(self):
        for arguments in [
            ["--use-local"],
            ["--synthetic-disposable", "--credentials-file", "other"],
            ["--synthetic-disposable", "--use-local", "--use-local"],
        ]:
            with (
                patch.object(P.sys, "argv", ["probe", *arguments]),
                patch.object(P, "load_credentials") as credentials,
                patch.object(P, "Sandbox") as sandbox,
                redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(P.main(), 2)
            credentials.assert_not_called()
            sandbox.assert_not_called()


class PlaidCleanupHoldSafety(IsolatedCleanupHold):
    def test_absent_marker_allows_guard_but_existing_marker_is_never_read_or_changed(self):
        P.ensure_no_cleanup_hold()
        original = b"synthetic-private-unresolved-item-detail"
        self.hold_path.write_bytes(original)
        with (
            patch.object(P.Path, "read_bytes", side_effect=AssertionError("Hold content was read")),
            patch.object(P.Path, "read_text", side_effect=AssertionError("Hold content was read")),
        ):
            with self.assertRaisesRegex(P.ProbeFailure, "^PRIOR_CLEANUP_REQUIRED$"):
                P.ensure_no_cleanup_hold()
        self.assertEqual(self.hold_path.read_bytes(), original)

    def test_link_or_unverifiable_marker_fails_closed_without_following_it(self):
        for operation in [
            Mock(return_value=SimpleNamespace()),
            Mock(side_effect=PermissionError("synthetic-private-path")),
        ]:
            with patch.object(P, "CLEANUP_HOLD_PATH", SimpleNamespace(lstat=operation)):
                with self.assertRaisesRegex(P.ProbeFailure, "^PRIOR_CLEANUP_REQUIRED$") as error:
                    P.ensure_no_cleanup_hold()
                self.assertNotIn("synthetic-private", str(error.exception))
                operation.assert_called_once_with()

    def test_existing_hold_blocks_both_cli_modes_before_credentials_or_network(self):
        self.hold_path.write_text("synthetic-private-unresolved-item", encoding="utf-8")
        for arguments in [["--synthetic-disposable"], ["--synthetic-disposable", "--use-local"]]:
            output, errors = io.StringIO(), io.StringIO()
            with (
                patch.object(P.sys, "argv", ["probe", *arguments]),
                patch.object(P, "load_credentials") as custody,
                patch.object(P.getpass, "getpass") as prompt,
                patch.object(P, "Sandbox") as sandbox,
                redirect_stdout(output),
                redirect_stderr(errors),
            ):
                self.assertEqual(P.main(), 1)
            custody.assert_not_called()
            prompt.assert_not_called()
            sandbox.assert_not_called()
            result = json.loads(output.getvalue())
            self.assertEqual(result["error_code"], "PRIOR_CLEANUP_REQUIRED")
            self.assertTrue(result["prior_cleanup_pending"])
            self.assertEqual(result["cleanup"], "not_attempted")
            self.assertFalse(result["passed"])
            self.assertNotIn("removed_token_rejected", result)
            self.assertNotIn("synthetic-private", output.getvalue() + errors.getvalue())

    def test_create_rechecks_current_hold_before_http_even_for_an_existing_client(self):
        client = P.Sandbox("synthetic-client", "synthetic-secret")
        opener = Mock()
        client._opener = opener
        self.hold_path.write_text("unresolved", encoding="utf-8")
        with self.assertRaisesRegex(P.ProbeFailure, "^PRIOR_CLEANUP_REQUIRED$"):
            client.post("/sandbox/public_token/create", {"institution_id": "ins_109508"})
        opener.open.assert_not_called()

    def test_hold_appearing_after_cli_check_prevents_creation_and_preserves_pending_receipt(self):
        paths = []

        class Opener:
            def open(inner, request, timeout):
                paths.append(request.full_url)
                self.hold_path.write_text("synthetic-private-unresolved-item", encoding="utf-8")
                return io.BytesIO(b"{}")

        output = io.StringIO()
        with (
            patch.object(P.sys, "argv", ["probe", "--synthetic-disposable", "--use-local"]),
            patch.object(
                P, "load_credentials", return_value=("synthetic-client", "synthetic-secret")
            ),
            patch.object(P.urllib.request, "build_opener", return_value=Opener()),
            redirect_stdout(output),
        ):
            self.assertEqual(P.main(), 1)
        self.assertEqual(paths, [P.BASE + "/institutions/get_by_id"])
        result = json.loads(output.getvalue())
        self.assertEqual(result["error_code"], "PRIOR_CLEANUP_REQUIRED")
        self.assertTrue(result["prior_cleanup_pending"])
        self.assertEqual(result["cleanup"], "not_attempted")
        self.assertFalse(result["passed"])

    def test_hold_does_not_block_owned_read_or_removal_and_is_never_cleared_by_them(self):
        self.hold_path.write_text("unresolved", encoding="utf-8")
        client = P.Sandbox("synthetic-client", "synthetic-secret")
        paths = []

        class Opener:
            def open(inner, request, timeout):
                paths.append(request.full_url)
                return io.BytesIO(b"{}")

        client._opener = Opener()
        client.post("/accounts/get", {"access_token": "synthetic-opaque-access"})
        client.post("/item/remove", {"access_token": "synthetic-opaque-access"})
        self.assertEqual(paths, [P.BASE + "/accounts/get", P.BASE + "/item/remove"])
        self.assertTrue(self.hold_path.exists())

    def test_cleanup_hold_has_no_cli_bypass_or_delete_option(self):
        self.hold_path.write_text("unresolved", encoding="utf-8")
        with (
            patch.object(
                P.sys, "argv", ["probe", "--synthetic-disposable", "--ignore-cleanup-hold"]
            ),
            patch.object(P, "load_credentials") as custody,
            patch.object(P, "Sandbox") as sandbox,
            redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(P.main(), 2)
        custody.assert_not_called()
        sandbox.assert_not_called()
        self.assertTrue(self.hold_path.exists())


if __name__ == "__main__":
    unittest.main()
