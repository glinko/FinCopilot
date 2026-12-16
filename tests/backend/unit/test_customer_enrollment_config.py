"""Native operator-file fences; Windows does not simulate POSIX success."""

import json
import os
import traceback
from types import SimpleNamespace
from uuid import uuid4

import httpx2 as httpx
import pytest
from fincopilot_api import customer_enrollment_config as control
from fincopilot_api import customer_enrollment_routes as routes
from fincopilot_api.app import create_app
from fincopilot_api.telemetry.server import MetricsConfig
from pydantic import SecretStr

KEY = "7" * 64
POSIX = pytest.mark.skipif(
    os.name != "posix",
    reason="Actual POSIX UID/mode/O_NOFOLLOW required; Windows fail-closed is tested separately",
)


def payload(settings, **changes):
    return {
        "app_env": settings.app_env,
        "data_mode": settings.data_mode,
        "instance_id": settings.instance_id,
        "run_id": str(uuid4()),
        "master_key": KEY,
        **changes,
    }


def private(tmp_path, settings, *, raw=None, **changes):
    path = tmp_path / "enrollment.private.json"
    path.write_bytes(json.dumps(payload(settings, **changes)).encode() if raw is None else raw)
    if os.name == "posix":
        path.chmod(0o600)
    return path


def load(path, settings, forbidden=()):
    return control.load_enrollment_control(path, settings, forbidden_keys=forbidden)


def denied(path, settings, forbidden=()):
    with pytest.raises(control.EnrollmentConfigurationError) as failure:
        load(path, settings, forbidden)
    error = failure.value
    rendered = "".join(traceback.TracebackException.from_exception(error).format())
    assert str(error) == "Enrollment configuration unavailable"
    assert all(
        secret not in rendered
        for secret in (
            KEY,
            settings.session_encryption_key.get_secret_value(),
            settings.oidc_client_secret.get_secret_value(),
            *(value.get_secret_value() for value in forbidden),
        )
    )
    assert str(path) not in str(error)
    assert error.__cause__ is None and error.__suppress_context__


def test_actual_platform_boundary_is_not_monkeypatched(tmp_path, settings):
    path = private(tmp_path, settings)
    if os.name == "posix":
        result = load(path, settings)
        assert result.master_key == SecretStr(KEY)
        assert path.stat().st_uid == os.getuid()
        assert path.stat().st_mode & 0o777 == 0o600
        assert KEY not in repr(result)
    else:
        denied(path, settings)


@POSIX
@pytest.mark.parametrize("mode", [0o400, 0o640, 0o644, 0o660, 0o700])
def test_actual_nonprivate_or_wrong_native_mode_is_denied(tmp_path, settings, mode):
    path = private(tmp_path, settings)
    path.chmod(mode)
    denied(path, settings)


@POSIX
def test_actual_file_symlink_and_parent_symlink_are_denied(tmp_path, settings):
    directory = tmp_path / "owned"
    directory.mkdir(mode=0o700)
    path = private(directory, settings)
    link = tmp_path / "linked.private.json"
    link.symlink_to(path)
    denied(link, settings)
    parent = tmp_path / "linked-parent"
    parent.symlink_to(directory, target_is_directory=True)
    denied(parent / path.name, settings)
    assert load(path, settings).master_key == SecretStr(KEY)


@POSIX
def test_actual_hardlinked_keyfile_is_denied_even_with_mode600(tmp_path, settings):
    path = private(tmp_path, settings)
    alias = tmp_path / "second.private.json"
    os.link(path, alias)
    assert path.stat().st_nlink == alias.stat().st_nlink == 2
    denied(path, settings)
    denied(alias, settings)


@POSIX
def test_real_file_owner_must_match_expected_operator_uid(tmp_path, settings, monkeypatch):
    path = private(tmp_path, settings)
    actual = path.stat().st_uid
    assert actual == os.getuid()
    # Change expected operator identity, not the actual stat/file metadata.
    monkeypatch.setattr(control.os, "getuid", lambda: actual + 1)
    denied(path, settings)


@POSIX
@pytest.mark.parametrize(
    "changes",
    [
        {"app_env": "review"},
        {"app_env": "production"},
        {"data_mode": "real"},
        {"instance_id": "b" * 32},
        {"instance_id": "not-a-nonce"},
        {"run_id": "invalid"},
        {"run_id": None},
        {"master_key": "short"},
        {"master_key": "G" * 64},
        {"unexpected": "not-allowed"},
    ],
)
def test_native_environment_nonce_and_schema_are_exact(tmp_path, settings, changes):
    denied(private(tmp_path, settings, **changes), settings)


@POSIX
def test_native_forbidden_identity_and_provider_key_reuse_is_denied(tmp_path, settings):
    path = private(tmp_path, settings)
    for key in (settings.session_encryption_key, settings.oidc_client_secret):
        path.write_text(
            json.dumps(payload(settings, master_key=key.get_secret_value())), encoding="utf-8"
        )
        denied(path, settings, (key,))
    path.write_text(json.dumps(payload(settings)), encoding="utf-8")
    denied(path, settings, (SecretStr(KEY),))
    assert load(path, settings, (SecretStr("8" * 64),)).master_key == SecretStr(KEY)


@POSIX
@pytest.mark.parametrize("raw", [b"", b"{", b"[]", b"null", b"\xff", b"x" * 4097])
def test_native_missing_corrupt_and_oversized_never_expose_input(tmp_path, settings, raw):
    denied(private(tmp_path, settings, raw=raw), settings)


@POSIX
def test_native_duplicate_keys_and_missing_required_fields_are_denied(tmp_path, settings):
    value = payload(settings)
    encoded = json.dumps(value)
    raw = (encoded[:-1] + ',"master_key":"' + KEY + '"}').encode()
    denied(private(tmp_path, settings, raw=raw), settings)
    del value["instance_id"]
    denied(private(tmp_path, settings, raw=json.dumps(value).encode()), settings)
    denied(tmp_path / "missing.private.json", settings)


@POSIX
def test_native_relative_parent_traversal_directory_and_fifo_are_denied(tmp_path, settings):
    path = private(tmp_path, settings)
    denied(type(path)(path.name), settings)
    denied(tmp_path / "subdir" / ".." / path.name, settings)
    denied(tmp_path, settings)
    fifo = tmp_path / "fifo.private"
    os.mkfifo(fifo, 0o600)
    denied(fifo, settings)  # O_NONBLOCK prevents an operator-file read from hanging.


@POSIX
def test_native_descriptor_is_closed_after_validation_failure(tmp_path, settings, monkeypatch):
    path = private(tmp_path, settings, master_key="invalid")
    original = control.os.open
    descriptors = []

    def tracked(*args, **kwargs):
        descriptor = original(*args, **kwargs)
        descriptors.append(descriptor)
        return descriptor

    monkeypatch.setattr(control.os, "open", tracked)
    denied(path, settings)
    assert len(descriptors) == 1
    with pytest.raises(OSError):
        os.fstat(descriptors[0])


async def test_real_default_bootstrap_is_off_but_documents_need_no_login(settings):
    # Actual lifespan creates only lazy local clients; no query, socket listen,
    # provider operation or external request is required for these endpoints.
    configured = settings.model_copy(
        update={
            "customer_enrollment_control_file": None,
            "sandbox_connector_file": None,
            "webhook_config_file": None,
            "privacy_control_file": None,
        }
    )
    app = create_app(configured, MetricsConfig(enabled=False))
    async with app.router.lifespan_context(app):
        assert app.state.customer_enrollment is None
        with pytest.raises(routes.HTTPException) as unavailable:
            routes.service(SimpleNamespace(app=app))
        assert unavailable.value.status_code == 503
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=configured.app_origin
        ) as client:
            response = await client.get("/api/v1/customer-enrollment/documents")
            assert response.status_code == 200
            assert set(response.json()) == {"terms", "privacy"}
            assert response.headers["cache-control"] == "no-store"
            assert (await client.get("/api/v1/customer-enrollment/status")).status_code == 401
