"""Disposable backend data storage ownership; no Docker or PostgreSQL execution."""

import ast
import copy
import json
import re
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
NAMESPACE = {"STACK": SimpleNamespace(StackError=RuntimeError), "json": json, "re": re}
TREE = ast.parse((ROOT / "scripts/verify-backend.py").read_text())
exec(
    compile(
        ast.Module(
            body=[
                node
                for node in TREE.body
                if isinstance(node, (ast.ClassDef, ast.FunctionDef))
                and node.name in {"BackendPostgresStorage", "cleanup_backend_resources"}
            ],
            type_ignores=[],
        ),
        "backend-storage",
        "exec",
    ),
    NAMESPACE,
)
Storage = NAMESPACE["BackendPostgresStorage"]
CLEANUP = NAMESPACE["cleanup_backend_resources"]
NONCE, SOURCE = "a" * 32, "b" * 64
PROJECT = "fincopilot-p003-" + NONCE[:12]


class DockerFixture:
    def __init__(self):
        self.volume = None
        self.containers = []
        self.calls = []
        self.foreign = "steady-review-data"
        self.fail_create_after_mutation = False
        self.extra_scoped = []

    def __call__(self, *arguments):
        self.calls.append(arguments)
        if arguments[:3] == ("volume", "ls", "--filter"):
            return "\n".join(
                self.extra_scoped
                + (
                    [self.volume["Name"]]
                    if self.volume
                    and self.volume["Labels"].get("com.docker.compose.project") == PROJECT
                    else []
                )
            )
        if arguments[:3] == ("volume", "ls", "--format"):
            return "\n".join([self.foreign] + ([self.volume["Name"]] if self.volume else []))
        if arguments[:2] == ("volume", "create"):
            labels = {
                arguments[i + 1].split("=", 1)[0]: arguments[i + 1].split("=", 1)[1]
                for i, value in enumerate(arguments)
                if value == "--label"
            }
            self.volume = {
                "Name": arguments[-1],
                "Driver": "local",
                "Scope": "local",
                "Options": None,
                "Labels": labels,
            }
            if self.fail_create_after_mutation:
                raise RuntimeError("private-create-output")
            return arguments[-1]
        if arguments[:2] == ("volume", "inspect"):
            return json.dumps([self.volume])
        if arguments[:2] == ("ps", "-aq"):
            return " ".join(str(index) for index in range(len(self.containers)))
        if arguments[0] == "inspect":
            return json.dumps(self.containers)
        raise AssertionError("Unexpected resource operation")


class BackendStorage(unittest.TestCase):
    def fixture(self):
        docker = DockerFixture()
        return Storage(docker, PROJECT, NONCE, SOURCE), docker

    def config(self):
        return {
            "name": PROJECT,
            "services": {
                "postgres": {
                    "tmpfs": ["/var/lib/postgresql/data:size=192m", "/tmp:size=1m"],
                    "volumes": [
                        {
                            "type": "bind",
                            "source": "/owned/postgres-init.sh",
                            "target": "/docker-entrypoint-initdb.d/10-fincopilot.sh",
                            "read_only": True,
                        }
                    ],
                    "mem_limit": "384m",
                    "cpus": 0.50,
                    "command": ["postgres", "-c", "max_connections=20"],
                },
                "redis": {"tmpfs": ["/data:size=16m"], "mem_limit": "64m"},
                "runner": {"mem_limit": "512m", "cpus": 0.75},
            },
            "networks": {"private": {"internal": True}},
        }

    def container(self, storage):
        return {
            "Config": {
                "Labels": {
                    "com.docker.compose.project": PROJECT,
                    "com.docker.compose.service": "postgres",
                    "cv.fincopilot.test-run": NONCE,
                }
            },
            "Mounts": [
                {"Type": "volume", "Name": storage.name, "Destination": storage.target, "RW": True}
            ],
        }

    def test_render_changes_only_pgdata_mount_preserves_limits_and_other_services(self):
        storage, _ = self.fixture()
        config = self.config()
        original = copy.deepcopy(config)
        rendered = storage.configure(config)
        self.assertEqual(rendered["services"]["postgres"]["tmpfs"], ["/tmp:size=1m"])
        for field in ("mem_limit", "cpus", "command"):
            self.assertEqual(
                rendered["services"]["postgres"][field], original["services"]["postgres"][field]
            )
        for service in ("redis", "runner"):
            self.assertEqual(rendered["services"][service], original["services"][service])
        self.assertEqual(rendered["networks"], original["networks"])
        self.assertEqual(
            rendered["services"]["postgres"]["volumes"][-1],
            {"type": "volume", "source": storage.key, "target": storage.target},
        )
        self.assertEqual(rendered["volumes"][storage.key]["name"], storage.name)

    def test_single_pgdata_tmpfs_key_is_removed_without_changing_other_mount(self):
        storage, _ = self.fixture()
        config = self.config()
        config["services"]["postgres"]["tmpfs"] = ["/var/lib/postgresql/data:size=512m"]
        self.assertNotIn("tmpfs", storage.configure(config)["services"]["postgres"])

    def test_changed_config_cannot_adopt_shared_storage_or_duplicate_data_mount(self):
        for change in (
            "foreign-project",
            "declared-volume",
            "data-bind",
            "missing-tmpfs",
            "duplicate-tmpfs",
        ):
            storage, _ = self.fixture()
            config = self.config()
            if change == "foreign-project":
                config["name"] = "steady-review"
            elif change == "declared-volume":
                config["volumes"] = {"foreign": {"name": "steady-review-data"}}
            elif change == "data-bind":
                config["services"]["postgres"]["volumes"].append(
                    {"type": "bind", "target": storage.target}
                )
            elif change == "missing-tmpfs":
                config["services"]["postgres"]["tmpfs"] = []
            else:
                config["services"]["postgres"]["tmpfs"].append("/var/lib/postgresql/data:size=512m")
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                storage.configure(config)

    def test_precreates_exact_labeled_local_volume_before_use(self):
        storage, docker = self.fixture()
        storage.create()
        self.assertEqual(docker.volume["Name"], storage.name)
        self.assertEqual(docker.volume["Labels"], storage.labels)
        self.assertEqual(docker.volume["Labels"]["cv.fincopilot.test-source"], SOURCE)
        self.assertTrue(storage.validate(required=True))
        self.assertFalse(any(call[0] in {"run", "build", "prune", "rm"} for call in docker.calls))

    def test_existing_even_matching_volume_is_never_adopted_as_fresh(self):
        storage, docker = self.fixture()
        storage.create()
        docker.calls.clear()
        with self.assertRaisesRegex(RuntimeError, "existing"):
            storage.create()
        self.assertFalse(any(call[:2] == ("volume", "create") for call in docker.calls))

    def test_each_ownership_driver_and_option_mismatch_denies_without_removal(self):
        template, _ = self.fixture()
        for field in (*template.labels, "Driver", "Scope", "Options", "Name"):
            storage, docker = self.fixture()
            storage.create()
            if field in storage.labels:
                docker.volume["Labels"][field] = "foreign-private-marker"
            else:
                docker.volume[field] = (
                    {"device": "/steady/shared"} if field == "Options" else "foreign"
                )
            with self.subTest(field=field), self.assertRaises(RuntimeError) as caught:
                storage.validate(required=True)
            self.assertNotIn("private-marker", str(caught.exception))
            self.assertFalse(any(call[:2] == ("volume", "rm") for call in docker.calls))

    def test_foreign_consumer_or_wrong_mount_never_authorizes_cleanup(self):
        for change in ("project", "nonce", "service", "name", "target", "readonly", "missing"):
            storage, docker = self.fixture()
            storage.create()
            container = self.container(storage)
            if change in {"project", "nonce", "service"}:
                key = {
                    "project": "com.docker.compose.project",
                    "nonce": "cv.fincopilot.test-run",
                    "service": "com.docker.compose.service",
                }[change]
                container["Config"]["Labels"][key] = "foreign"
            elif change == "missing":
                container["Mounts"] = []
            elif change == "readonly":
                container["Mounts"][0]["RW"] = False
            else:
                container["Mounts"][0]["Name" if change == "name" else "Destination"] = "foreign"
            docker.containers = [container]
            compose = Mock()
            with self.subTest(change=change), redirect_stdout(StringIO()):
                self.assertFalse(CLEANUP(storage, compose, lambda: None, original_failure=True))
            compose.assert_not_called()

    def test_owned_volume_is_removed_even_if_postgres_container_is_missing(self):
        storage, docker = self.fixture()
        storage.create()

        def compose(*arguments, **kwargs):
            self.assertEqual(arguments, ("down", "--volumes", "--timeout", "15"))
            self.assertEqual(kwargs, {"timeout": 60})
            docker.volume = None

        self.assertTrue(CLEANUP(storage, compose, lambda: None))
        self.assertIsNone(docker.volume)
        self.assertEqual(docker.foreign, "steady-review-data")

    def test_profile_restart_recreates_fresh_storage_after_guarded_disposal(self):
        storage, docker = self.fixture()
        storage.create()
        first = docker.volume
        self.assertTrue(
            CLEANUP(storage, lambda *args, **kwargs: setattr(docker, "volume", None), lambda: None)
        )
        storage.create()
        self.assertIsNot(docker.volume, first)
        self.assertEqual(docker.volume["Labels"], first["Labels"])

    def test_uncertain_creation_still_uses_labeled_cleanup_without_container_assumption(self):
        storage, docker = self.fixture()
        docker.fail_create_after_mutation = True
        with self.assertRaises(RuntimeError):
            storage.create()
        self.assertIsNotNone(docker.volume)
        self.assertTrue(
            CLEANUP(storage, lambda *args, **kwargs: setattr(docker, "volume", None), lambda: None)
        )

    def test_cleanup_failure_preserves_primary_test_exception_and_retains_volume(self):
        storage, docker = self.fixture()
        storage.create()
        failed = Mock(side_effect=RuntimeError("private-cleanup-output"))
        output = StringIO()
        with self.assertRaisesRegex(ValueError, "original-test-failure"):
            try:
                raise ValueError("original-test-failure")
            finally:
                with redirect_stdout(output):
                    self.assertFalse(CLEANUP(storage, failed, lambda: None, original_failure=True))
        self.assertEqual(
            json.loads(output.getvalue()), {"event": "backend_cleanup", "verified": False}
        )
        self.assertIsNotNone(docker.volume)
        self.assertNotIn("private-cleanup-output", output.getvalue())
        with (
            redirect_stdout(StringIO()),
            self.assertRaisesRegex(RuntimeError, "cleanup incomplete"),
        ):
            CLEANUP(storage, failed, lambda: None)
        with patch("builtins.print", side_effect=OSError("private-log-output")):
            self.assertFalse(CLEANUP(storage, failed, lambda: None, original_failure=True))

    def test_failed_ownership_prevents_down_and_original_failure_is_not_masked(self):
        storage, docker = self.fixture()
        storage.create()
        compose = Mock()
        with redirect_stdout(StringIO()):
            self.assertFalse(
                CLEANUP(
                    storage,
                    compose,
                    Mock(side_effect=RuntimeError("foreign")),
                    original_failure=True,
                )
            )
        compose.assert_not_called()
        self.assertIsNotNone(docker.volume)

    def test_cleanup_cannot_claim_success_when_storage_or_containers_survive(self):
        for surviving in ("volume", "container"):
            storage, docker = self.fixture()
            storage.create()
            docker.containers = [self.container(storage)]

            def compose(*args, **kwargs):
                if surviving == "volume":
                    docker.containers = []
                else:
                    docker.volume = None

            with self.subTest(surviving=surviving), redirect_stdout(StringIO()):
                self.assertFalse(CLEANUP(storage, compose, lambda: None, original_failure=True))

    def test_invalid_project_nonce_or_source_never_selects_any_resource(self):
        for project, nonce, source in (
            ("fincopilot-review", NONCE, SOURCE),
            (PROJECT, "../unsafe", SOURCE),
            (PROJECT, NONCE, "private-marker"),
        ):
            docker = Mock()
            with self.subTest(project=project), self.assertRaises(RuntimeError):
                Storage(docker, project, nonce, source)
            docker.assert_not_called()

    def test_unexpected_project_labeled_volume_refuses_down_even_without_pg_container(self):
        storage, docker = self.fixture()
        storage.create()
        docker.extra_scoped = [PROJECT + "_foreign-data"]
        compose = Mock()
        with redirect_stdout(StringIO()):
            self.assertFalse(CLEANUP(storage, compose, lambda: None, original_failure=True))
        compose.assert_not_called()
        self.assertIsNotNone(docker.volume)


if __name__ == "__main__":
    unittest.main()
