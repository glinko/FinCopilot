#!/usr/bin/env python3
"""Private operator custody for one BFF-created Quiltt Sandbox test Profile.

No Profile creation, issuer authority or database authorization is implemented here.
Callers supply the fixture's actual read-only SQL projection and session cleanup
proof. Nothing in this module prints configuration, identifiers or HTTP bodies.
"""

import json
import os
import re
import secrets
import stat
import urllib.error
import urllib.request
from pathlib import Path
from uuid import UUID

LIMIT = 16384
# The custody script also runs outside the API virtual environment.
SCHEMA_SHA256 = "c9e8fa059d3c2328f7a3a272e46b8e74f86e956032e58cf4966e69f62d06dac1"
REVIEWED_REFERENCES = {"MX": "p230_mx", "FINICITY": "p230_finicity"}
INTAKE_FIELDS = {
    "api_key",
    "environment_id",
    "connector_id",
    "expected_connectivity_origin",
    "environment",
    "api_version",
}
PROFILE_FIELDS = {
    "tenant_id",
    "configuration_id",
    "actor_id",
    "workspace_id",
    "context_id",
    "request_id",
    "remote_uuid",
    "remote_id",
}


class FixtureFailure(Exception):
    """Closed diagnostic: never include a path, credential or provider payload."""


def require(value):
    if not value:
        raise FixtureFailure("Hosted fixture check failed")


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value)
        value[key] = item
    return value


def private_directory(path):
    require(os.name == "posix" and path.is_absolute() and ".." not in path.parts)
    require(not any(part.is_symlink() for part in (path, *path.parents)))
    info = path.stat()
    require(stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700)
    require(info.st_uid == os.getuid())


def read_private(path, *, owner=None):
    require(os.name == "posix" and hasattr(os, "O_NOFOLLOW"))
    require(path.is_absolute() and not path.is_symlink())
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(descriptor)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
        require(stat.S_IMODE(info.st_mode) == 0o600 and info.st_size <= LIMIT)
        require(info.st_uid == (os.getuid() if owner is None else owner))
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(LIMIT + 1)
        require(len(raw) <= LIMIT)
        return json.loads(raw, object_pairs_hook=unique_object)
    except (ValueError, UnicodeError, RecursionError):
        raise FixtureFailure("Hosted fixture check failed") from None
    finally:
        os.close(descriptor)


def write_private(path, value):
    raw = json.dumps(value, separators=(",", ":"), sort_keys=True).encode()
    require(len(raw) <= LIMIT)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def intake(value):
    """Check both settings and require separate extended-history cost evidence.

    The Connector can offer either route. These operator observations are
    local to intake and must never gate cleanup of an already owned Profile.
    """
    require(isinstance(value, dict))
    if value.get("expected_connectivity_origin") in tuple(REVIEWED_REFERENCES):
        settings = value.get("extended_history")
        require(type(settings) is dict and set(settings) == set(REVIEWED_REFERENCES))
        if all(enabled is True for enabled in settings.values()):
            require(value.get("extended_history_no_charge_confirmed") is True)
        else:
            require(all(enabled is False for enabled in settings.values()))
            require("extended_history_no_charge_confirmed" not in value)
        local = {"extended_history", "extended_history_no_charge_confirmed"}
        _validate_configuration({k: v for k, v in value.items() if k not in local})
        return value
    return _validate_configuration(value)


def _validate_configuration(value):
    require(isinstance(value, dict))
    origin = value.get("expected_connectivity_origin")
    require(type(origin) is str and origin in ("PLAID", *REVIEWED_REFERENCES))
    reviewed = origin in REVIEWED_REFERENCES
    require(set(value) == INTAKE_FIELDS | ({"reviewed_sandbox"} if reviewed else set()))
    require(value["environment"] == "sandbox")
    require(value["api_version"] == "2026-04-01")
    if reviewed:
        pin = value["reviewed_sandbox"]
        require(
            type(pin) is dict
            and set(pin)
            == {
                "origin",
                "environment_id",
                "connector_id",
                "schema_sha256",
                "dashboard_rechecked",
                "rights_confirmed",
                "no_charge_confirmed",
                "mx_enrichment",
            }
        )
        require(
            pin["origin"] == origin
            and pin["environment_id"] == value["environment_id"]
            and pin["connector_id"] == value["connector_id"]
            and pin["schema_sha256"] == SCHEMA_SHA256
            and pin["dashboard_rechecked"] is True
            and pin["rights_confirmed"] is True
            and pin["no_charge_confirmed"] is True
            and pin["mx_enrichment"] is False
        )
    # The owned import reader enforces a 22-character minimum. Fail before launch.
    minimum = 22 if reviewed else 16
    require(isinstance(value["api_key"], str) and minimum <= len(value["api_key"]) <= 256)
    require(all(33 <= ord(char) <= 126 for char in value["api_key"]))
    require(
        isinstance(value["environment_id"], str)
        and re.fullmatch(r"env_[A-Za-z0-9]{1,100}", value["environment_id"])
    )
    require(
        isinstance(value["connector_id"], str)
        and re.fullmatch(r"[a-z0-9]{6,30}", value["connector_id"])
    )
    return value


def uuid_text(value):
    require(isinstance(value, (UUID, str)))
    try:
        return str(UUID(str(value)))
    except ValueError:
        raise FixtureFailure("Hosted fixture check failed") from None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class HttpxResponse:
    """One bounded metadata read, retaining urllib's context-manager interface."""

    def __init__(self, client, manager, response):
        self.status = response.status_code
        self.headers = response.headers
        self._client = client
        self._manager = manager
        self._response = response
        self._closed = False
        self._read = False

    def read(self, amount):
        require(type(amount) is int and 0 <= amount <= LIMIT + 1 and not self._read)
        self._read = True
        raw = bytearray()
        if amount:
            for chunk in self._response.iter_bytes(chunk_size=LIMIT + 1):
                raw.extend(chunk[: amount - len(raw)])
                if len(raw) >= amount:
                    break
        return bytes(raw)

    def close(self):
        if not self._closed:
            self._closed = True
            try:
                self._manager.__exit__(None, None, None)
            finally:
                self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *_error):
        self.close()


class HttpxOpener:
    """Lazy pinned-runtime transport; no redirect, proxy, retry or TLS bypass."""

    def open(self, request, *, timeout):
        # Private custody/intake imports remain standard-library-only. The
        # already-pinned operator runtime supplies httpx2 only when networking.
        import httpx2

        require(timeout == 12)
        url = request.full_url
        method = request.get_method()
        require(
            (url == "https://auth.quiltt.io/v1/introspect/api_key" and method == "POST")
            or (
                method in {"GET", "DELETE"}
                and re.fullmatch(
                    r"https://api\.quiltt\.io/v1/profiles/[0-9a-f]{8}-[0-9a-f]{4}-"
                    r"[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
                    url,
                )
            )
        )
        client = httpx2.Client(timeout=12, trust_env=False, follow_redirects=False, verify=True)
        try:
            manager = client.stream(
                method, url, headers=dict(request.header_items()), content=request.data
            )
            response = manager.__enter__()
        except Exception:
            client.close()
            raise FixtureFailure("Hosted cleanup unavailable") from None
        result = HttpxResponse(client, manager, response)
        if not 200 <= response.status_code < 300:
            result.close()  # Error/redirect bodies are never iterated or materialized.
            raise urllib.error.HTTPError(
                url, response.status_code, "Hosted cleanup unavailable", response.headers, None
            )
        return result


class ProfileCleanupPort:
    """One fixed-host metadata GET/DELETE attempt; no proxy, redirect or retry."""

    def __init__(self, api_key, environment_id, *, opener=None):
        require(isinstance(api_key, str) and 16 <= len(api_key) <= 256)
        require(all(33 <= ord(char) <= 126 for char in api_key))
        require(
            isinstance(environment_id, str)
            and re.fullmatch(r"env_[A-Za-z0-9]{1,100}", environment_id)
        )
        self._key = api_key
        self._environment_id = environment_id
        self._opener = opener if opener is not None else HttpxOpener()

    def __repr__(self):
        return "ProfileCleanupPort(sandbox, private)"

    def verify_environment(self):
        request = urllib.request.Request(
            "https://auth.quiltt.io/v1/introspect/api_key",
            method="POST",
            headers={
                "Authorization": "Bearer " + self._key,
                "Quiltt-Version": "2026-04-01",
                "Accept": "application/json",
            },
        )
        try:
            with self._opener.open(request, timeout=12) as response:
                require(response.status == 200)
                require(response.headers.get("Quiltt-Version") in {None, "2026-04-01"})
                raw = response.read(LIMIT + 1)
                require(len(raw) <= LIMIT)
                value = json.loads(raw, object_pairs_hook=unique_object)
                require(isinstance(value, dict) and value.get("apiVersion") == "2026-04-01")
                environment = value.get("environment")
                require(
                    isinstance(environment, dict)
                    and environment.get("id") == self._environment_id
                    and environment.get("mode") == "SANDBOX"
                )
        except urllib.error.HTTPError as error:
            error.close()
            raise FixtureFailure("Hosted cleanup unavailable") from None
        except Exception:
            raise FixtureFailure("Hosted cleanup unavailable") from None

    def _request(self, method, remote_uuid):
        require(method in {"GET", "DELETE"})
        identity = uuid_text(remote_uuid)
        request = urllib.request.Request(
            "https://api.quiltt.io/v1/profiles/" + identity,
            method=method,
            headers={
                "Authorization": "Bearer " + self._key,
                "Quiltt-Version": "2026-04-01",
                "Accept": "application/json",
            },
        )
        try:
            with self._opener.open(request, timeout=12) as response:
                code = response.status
                if 200 <= code < 300:
                    require(response.headers.get("Quiltt-Version") == "2026-04-01")
                if method == "GET" and code == 200:
                    raw = response.read(LIMIT + 1)
                    require(len(raw) <= LIMIT)
                    value = json.loads(raw, object_pairs_hook=unique_object)
                    require(isinstance(value, dict))
                    require(value.get("uuid") == identity)
                    identifier = value.get("id")
                    require(
                        isinstance(identifier, str)
                        and re.fullmatch(r"p_[A-Za-z0-9]{1,120}", identifier)
                    )
                    return code, identifier
                return code, None
        except urllib.error.HTTPError as error:
            code = error.code
            error.close()  # Never read an error body.
            return code, None
        except Exception:
            raise FixtureFailure("Hosted cleanup unavailable") from None

    def get(self, remote_uuid):
        return self._request("GET", remote_uuid)

    def delete(self, remote_uuid):
        return self._request("DELETE", remote_uuid)[0]


class HostedFixture:
    def __init__(self, directory, metadata):
        self.directory = directory
        self.nonce = metadata["nonce"]
        self.source_revision = metadata["source_revision"]
        self._metadata = metadata
        self.intake_path = directory / "intake.private.json"
        self.descriptor_path = directory / "connector.private.json"
        self.operator_path = directory / "operator.private.json"
        self.postgres_data_path = directory / "postgres"

    def __repr__(self):
        return "HostedFixture(sandbox, private)"

    @classmethod
    def create(cls, parent, nonce, source_revision):
        parent = Path(parent)
        private_directory(parent)
        require(isinstance(nonce, str) and re.fullmatch(r"[a-f0-9]{32}", nonce))
        require(
            isinstance(source_revision, str) and re.fullmatch(r"[a-f0-9]{7,40}", source_revision)
        )
        directory = parent / ("quiltt-hosted-" + nonce)
        directory.mkdir(mode=0o700)  # Exclusive: never reuse an old remote intent.
        metadata = {
            "version": 1,
            "nonce": nonce,
            "source_revision": source_revision,
            "phase": "prepared",
            "binding": None,
            "profile": None,
            "delete_attempted": False,
        }
        write_private(directory / "state.private.json", metadata)
        return cls(directory, metadata)

    @classmethod
    def open(cls, directory, expected_source_revision=None):
        directory = Path(directory)
        private_directory(directory)
        metadata = read_private(directory / "state.private.json")
        require(
            isinstance(metadata, dict)
            and set(metadata)
            == {
                "version",
                "nonce",
                "source_revision",
                "phase",
                "binding",
                "profile",
                "delete_attempted",
            }
            | ({"reviewed_sandbox"} if "reviewed_sandbox" in metadata else set())
        )
        if "reviewed_sandbox" in metadata:
            require(metadata["phase"] != "prepared" and type(metadata["reviewed_sandbox"]) is dict)
        require(type(metadata["version"]) is int and metadata["version"] == 1)
        require(
            isinstance(metadata["nonce"], str) and re.fullmatch(r"[a-f0-9]{32}", metadata["nonce"])
        )
        require(directory.name == "quiltt-hosted-" + metadata["nonce"])
        require(
            isinstance(metadata["source_revision"], str)
            and re.fullmatch(r"[a-f0-9]{7,40}", metadata["source_revision"])
        )
        require(
            expected_source_revision is None
            or metadata["source_revision"] == expected_source_revision
        )
        require(metadata["phase"] in {"prepared", "configured", "armed", "clean"})
        require(type(metadata["delete_attempted"]) is bool)
        if metadata["phase"] != "prepared":
            cls._binding(metadata["binding"])
            require(
                all(
                    metadata["binding"][name] is not None
                    for name in ("tenant_id", "configuration_id")
                )
            )
            if metadata["phase"] in {"armed", "clean"}:
                require(
                    all(
                        metadata["binding"][name] is not None
                        for name in ("actor_id", "workspace_id")
                    )
                )
        else:
            require(
                metadata["binding"] is None
                and metadata["profile"] is None
                and not metadata["delete_attempted"]
            )
        if metadata["profile"] is not None:
            cls._profile(metadata["profile"])
            require(metadata["phase"] in {"armed", "clean"})
            require(
                all(metadata["profile"][key] == item for key, item in metadata["binding"].items())
            )
        require(not metadata["delete_attempted"] or metadata["profile"] is not None)
        return cls(directory, metadata)

    @staticmethod
    def _binding(value):
        require(
            isinstance(value, dict)
            and set(value)
            == {
                "tenant_id",
                "configuration_id",
                "actor_id",
                "workspace_id",
            }
        )
        for name, item in value.items():
            require(
                (name in {"actor_id", "workspace_id"} and item is None) or uuid_text(item) == item
            )

    @staticmethod
    def _profile(value):
        require(isinstance(value, dict) and set(value) == PROFILE_FIELDS)
        for name, item in value.items():
            if name != "remote_id":
                require(uuid_text(item) == item)
        require(
            value["remote_id"] is None
            or (
                isinstance(value["remote_id"], str)
                and re.fullmatch(r"p_[A-Za-z0-9]{1,120}", value["remote_id"])
            )
        )

    def _save(self):
        private_directory(self.directory)
        temporary = self.directory / ("state-" + secrets.token_hex(8) + ".tmp")
        write_private(temporary, self._metadata)
        os.replace(temporary, self.directory / "state.private.json")
        descriptor = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def planned_origin(self):
        require(self._metadata["phase"] == "prepared")
        return intake(read_private(self.intake_path))["expected_connectivity_origin"]

    def configure(self, tenant_id, configuration_id, reference, assign_api_owner):
        require(self._metadata["phase"] == "prepared")
        require(isinstance(reference, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", reference))
        value = intake(read_private(self.intake_path))
        origin = value["expected_connectivity_origin"]
        if origin in REVIEWED_REFERENCES:
            require(reference == REVIEWED_REFERENCES[origin])
        else:
            require(reference not in REVIEWED_REFERENCES.values())
        vault_key, cleanup_key = secrets.token_hex(32), secrets.token_hex(32)
        require(len({vault_key, cleanup_key, value["api_key"]}) == 3)
        descriptor = {
            "tenant_id": uuid_text(tenant_id),
            "configuration_id": uuid_text(configuration_id),
            "environment_id": value["environment_id"],
            "connector_id": value["connector_id"],
            "provider": {
                "reference": reference,
                "api_key": value["api_key"],
                "environment": "sandbox",
                "api_version": "2026-04-01",
                "expected_connectivity_origin": origin,
            },
            "vault_key": vault_key,
            "cleanup_key": cleanup_key,
        }
        if origin in REVIEWED_REFERENCES:
            descriptor["provider"]["reviewed_sandbox"] = {
                **value["reviewed_sandbox"],
                "tenant_id": descriptor["tenant_id"],
                "configuration_id": descriptor["configuration_id"],
                "reference": reference,
            }
        write_private(self.operator_path, descriptor)
        write_private(self.descriptor_path, descriptor)
        assign_api_owner(self.descriptor_path)
        # The operator cannot necessarily read after chown. Validate inode metadata,
        # not secret contents; API uses its own strict SandboxConfig loader.
        info = self.descriptor_path.lstat()
        require(
            stat.S_ISREG(info.st_mode)
            and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_uid == 10001
            and info.st_nlink == 1
        )
        self._metadata["binding"] = {
            "tenant_id": descriptor["tenant_id"],
            "configuration_id": descriptor["configuration_id"],
            "actor_id": None,
            "workspace_id": None,
        }
        if origin in REVIEWED_REFERENCES:
            self._metadata["reviewed_sandbox"] = descriptor["provider"]["reviewed_sandbox"]
        self._metadata["phase"] = "configured"
        self._save()
        self.intake_path.unlink()
        return self.descriptor_path

    def operator_configuration(self):
        """Backend-only secret access for SQL bootstrap and exact cleanup recovery."""
        require(self._metadata["phase"] in {"configured", "armed", "clean"})
        value = read_private(self.operator_path)
        require(
            isinstance(value, dict)
            and set(value)
            == {
                "tenant_id",
                "configuration_id",
                "environment_id",
                "connector_id",
                "provider",
                "vault_key",
                "cleanup_key",
            }
        )
        require(
            value["tenant_id"] == self._metadata["binding"]["tenant_id"]
            and value["configuration_id"] == self._metadata["binding"]["configuration_id"]
        )
        provider = value["provider"]
        reviewed = "reviewed_sandbox" in self._metadata
        require(
            isinstance(provider, dict)
            and set(provider)
            == {
                "reference",
                "api_key",
                "environment",
                "api_version",
                "expected_connectivity_origin",
            }
            | ({"reviewed_sandbox"} if reviewed else set())
        )
        extra = {}
        if reviewed:
            pin = provider["reviewed_sandbox"]
            require(type(pin) is dict and pin == self._metadata["reviewed_sandbox"])
            require(all(pin.get(k) == value[k] for k in ("tenant_id", "configuration_id")))
            origin = provider["expected_connectivity_origin"]
            require(type(origin) is str and origin in REVIEWED_REFERENCES)
            require(pin.get("reference") == provider["reference"] == REVIEWED_REFERENCES[origin])
            extra["reviewed_sandbox"] = {
                k: v
                for k, v in pin.items()
                if k not in ("tenant_id", "configuration_id", "reference")
            }
        else:
            require(provider["reference"] not in REVIEWED_REFERENCES.values())
        _validate_configuration(
            {
                **{
                    name: provider[name]
                    for name in (
                        "api_key",
                        "environment",
                        "api_version",
                        "expected_connectivity_origin",
                    )
                },
                "environment_id": value["environment_id"],
                "connector_id": value["connector_id"],
                **extra,
            }
        )
        require(
            isinstance(provider["reference"], str)
            and re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", provider["reference"])
        )
        require(
            all(
                isinstance(value[name], str) and re.fullmatch(r"[a-f0-9]{64}", value[name])
                for name in ("vault_key", "cleanup_key")
            )
        )
        require(len({value["vault_key"], value["cleanup_key"], provider["api_key"]}) == 3)
        return value

    def arm(self, actor_id, workspace_id):
        require(self._metadata["phase"] == "configured")
        self._metadata["binding"].update(
            actor_id=uuid_text(actor_id), workspace_id=uuid_text(workspace_id)
        )
        self._metadata["phase"] = "armed"
        self._save()

    def record_profile(self, projection):
        require(self._metadata["phase"] == "armed")
        self._profile(projection)
        require(all(projection[key] == value for key, value in self._metadata["binding"].items()))
        previous = self._metadata["profile"]
        require(
            previous is None
            or (
                all(previous[key] == projection[key] for key in PROFILE_FIELDS - {"remote_id"})
                and previous["remote_id"] in {None, projection["remote_id"]}
            )
        )
        self._metadata["profile"] = dict(projection)
        self._save()

    @property
    def teardown_safe(self):
        return self._metadata["phase"] in {"prepared", "configured", "clean"}

    def cleanup(self, port, *, sessions_revoked, no_profile_confirmed=False):
        require(type(sessions_revoked) is bool and type(no_profile_confirmed) is bool)
        require(self._metadata["phase"] in {"armed", "clean"})
        if self._metadata["phase"] == "clean":
            return "clean"
        if not sessions_revoked:
            return "pending"
        profile = self._metadata["profile"]
        if profile is None:
            if not no_profile_confirmed:
                return "pending"
        else:
            try:
                port.verify_environment()
                status, remote_id = port.get(profile["remote_uuid"])
                if status == 404:
                    # A creating/uncertain POST can still finish after this GET.
                    # Absence without a known creation receipt is not a safe
                    # teardown proof; retain its committed intent for recovery.
                    if profile["remote_id"] is None:
                        return "pending"
                else:
                    require(
                        status == 200
                        and isinstance(remote_id, str)
                        and re.fullmatch(r"p_[A-Za-z0-9]{1,120}", remote_id)
                    )
                    require(profile["remote_id"] in {None, remote_id})
                    if profile["remote_id"] is None:
                        # Reconcile the committed BFF-owned UUID, never a caller-
                        # selected remote Profile, after an uncertain create.
                        profile["remote_id"] = remote_id
                        self._save()
                    if self._metadata["delete_attempted"]:
                        return "pending"  # Reconcile only: never repeat an uncertain mutation.
                    self._metadata["delete_attempted"] = True
                    self._save()
                    if port.delete(profile["remote_uuid"]) != 204:
                        return "pending"
                    status, _ = port.get(profile["remote_uuid"])
                    if status != 404:
                        return "pending"
            except Exception:
                return "pending"
        self._metadata["phase"] = "clean"
        self._save()
        return "clean"
