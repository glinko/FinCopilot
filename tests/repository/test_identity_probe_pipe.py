"""Private probe framing and failure policy, without a Docker daemon."""

import ast
import importlib.util
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "identity_probe_pipe", ROOT / "scripts/identity-probe-pipe.py"
)
pipe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pipe)
API = "a" * 64
CLIENTS = {
    key: f"""
import json,sys
assert 'previous' not in locals()
previous = json.loads(sys.stdin.read())
print(json.dumps({{'name': '{key}', 'data': previous}}))
"""
    for key in ("admin", "credential", "contact")
}


def child_run(clients, data):
    return subprocess.run(
        [sys.executable, "-u", "-c", pipe._source(clients)],
        input=data,
        capture_output=True,
        timeout=10,
    )


class ChildTests(unittest.TestCase):
    def test_real_client_constants_form_valid_functions(self):
        scripts = {}
        for name, script, variable in (
            ("admin", "identity-capture-harness", "ADMIN_CLIENT"),
            ("credential", "credential-revocation-fixture", "CLIENT"),
            ("contact", "credential-revocation-fixture", "CONTACT_CLIENT"),
        ):
            source = (ROOT / f"scripts/{script}.py").read_text(encoding="utf-8")
            (scripts[name],) = [
                item.value.value
                for item in ast.parse(source).body
                if isinstance(item, ast.Assign) and getattr(item.targets[0], "id", None) == variable
            ]
        compile(pipe._source(scripts), "<owned-probe>", "exec")

    def test_fresh_locals_and_multiline_payload_is_only_data(self):
        calls = [(1, "admin"), (2, "admin"), (3, "contact"), (4, "credential")]
        data = b""
        for index, name in calls:
            payload = json.dumps({"index": index, "text": "\nraise SystemExit(1)"}, indent=2)
            data += json.dumps([index, name, payload]).encode() + b"\n"
        result = child_run(CLIENTS, data)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        responses = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(responses), len(calls))
        for (index, name), (sequence, raw) in zip(calls, responses, strict=True):
            value = json.loads(raw)
            self.assertEqual(
                (index, name, index), (sequence, value["name"], value["data"]["index"])
            )

    def test_child_errors_terminate_without_partial_output_or_trace(self):
        for body in (
            "print('private'); raise SystemExit('private')",
            "print('private')",
            "print('x' * 32769)",
        ):
            result = child_run({**CLIENTS, "admin": body}, b'[1,"admin","{}"]\n')
            self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"", b""))


class ParentTests(unittest.TestCase):
    def setUp(self):
        self.child = Mock()
        self.child.poll.return_value = None
        self.launch = self.enterContext(
            patch.object(pipe.subprocess, "Popen", return_value=self.child)
        )
        self.enterContext(patch.object(pipe.os, "set_blocking"))

    def test_ambiguous_target_and_dynamic_commands_rejected(self):
        for target in ("api", API[:12], "--help"):
            with self.assertRaises(pipe.ProbePipeError):
                pipe.ProbePipe(target, CLIENTS)
        with self.assertRaises(pipe.ProbePipeError):
            pipe.ProbePipe(API, {**CLIENTS, "shell": "pass"})
        self.launch.assert_not_called()

    def test_fixed_invocation_and_idempotent_cleanup(self):
        client = pipe.ProbePipe(API, CLIENTS)
        with patch.object(pipe, "_exchange", return_value=b'[1,"{}"]\n') as exchange:
            self.assertEqual(client.request("contact", '{"private":"sensitive"}'), "{}")
            self.assertIn(b"sensitive", exchange.call_args.args[1])
        command = self.launch.call_args.args[0]
        self.assertNotIn("sensitive", str(command))
        self.assertEqual(
            command[:-1],
            [
                "sudo",
                "-n",
                "docker",
                "--host",
                "unix:///var/run/docker.sock",
                "exec",
                "-i",
                "--user",
                "10001:10001",
                API,
                "python",
                "-u",
                "-c",
            ],
        )
        self.assertEqual(self.launch.call_args.kwargs["stderr"], subprocess.DEVNULL)
        self.assertEqual(set(self.launch.call_args.kwargs["env"]), {"PATH"})
        client.close()
        client.close()
        self.child.stdin.close.assert_called_once()
        self.child.stdout.close.assert_called_once()

    def test_timeout_wrong_sequence_and_bad_json_never_retried(self):
        for outcome in (TimeoutError("sensitive"), b'[2,"{}"]', b"not json", b'[1,"null"]'):
            client = pipe.ProbePipe(API, CLIENTS)
            with patch.object(pipe, "_exchange", side_effect=[outcome]) as exchange:
                for _ in range(2):
                    with self.assertRaises(pipe.ProbePipeError) as error:
                        client.request("admin", "{}")
                    self.assertNotIn("sensitive", str(error.exception))
                exchange.assert_called_once()

    def test_invalid_request_does_not_write(self):
        with patch.object(pipe, "_exchange") as exchange:
            for name, payload in (("exec", "{}"), ("admin", "[]"), ("contact", " " * 16384 + "{}")):
                with self.assertRaises(pipe.ProbePipeError):
                    pipe.ProbePipe(API, CLIENTS).request(name, payload)
            exchange.assert_not_called()


@unittest.skipUnless(os.name == "posix", "Anonymous pipe selectors require POSIX")
class PipeTests(unittest.TestCase):
    def test_real_io_reuses_child_for_large_requests(self):
        popen = subprocess.Popen

        def local(command, **kwargs):
            return popen([sys.executable, "-u", "-c", command[-1]], **kwargs)

        with patch.object(pipe.subprocess, "Popen", side_effect=local) as start:
            client = pipe.ProbePipe(API, CLIENTS)
            try:
                for size in (100, 26000, 100):
                    value = {"content": "x" * size}
                    raw = client.request("credential", json.dumps(value))
                    self.assertEqual(json.loads(raw)["data"], value)
                start.assert_called_once()
            finally:
                client.close()
