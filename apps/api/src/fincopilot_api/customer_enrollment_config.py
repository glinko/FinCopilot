"""Optional operator-owned enrollment key; no public activation or delivery."""

import json
import os
import stat
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import ConfigDict, Field, SecretStr

from fincopilot_api.contracts import ApiModel
from fincopilot_api.customer_enrollment import EnrollmentService
from fincopilot_api.settings import Settings


class EnrollmentConfigurationError(Exception):
    pass


class EnrollmentControl(ApiModel):
    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)
    app_env: Literal["development", "review"]
    data_mode: Literal["synthetic"]
    instance_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    run_id: UUID
    master_key: SecretStr = Field(repr=False)


def load_enrollment_control(
    path: Path, settings: Settings, *, forbidden_keys: tuple[SecretStr, ...]
) -> EnrollmentControl:
    descriptor = None
    try:
        if os.name != "posix" or not path.is_absolute() or ".." in path.parts:
            raise ValueError
        if any(parent.is_symlink() for parent in (path, *path.parents)):
            raise ValueError
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_nlink != 1
            or not 0 < info.st_size <= 4096
        ):
            raise ValueError
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            raise ValueError

        def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
            value: dict[str, object] = {}
            for key, item in pairs:
                if key in value:
                    raise ValueError
                value[key] = item
            return value

        control = EnrollmentControl.model_validate(json.loads(raw, object_pairs_hook=unique))
        if (control.app_env, control.data_mode, control.instance_id) != (
            settings.app_env,
            settings.data_mode,
            settings.instance_id,
        ) or control.master_key in forbidden_keys:
            raise ValueError
        # Validate the actual service contract without retaining or logging raw key material.
        EnrollmentService(control.master_key, control.run_id, settings.app_origin)
        return control
    except Exception:
        raise EnrollmentConfigurationError("Enrollment configuration unavailable") from None
    finally:
        if descriptor is not None:
            os.close(descriptor)
