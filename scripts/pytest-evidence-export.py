"""Opt-in source-bound sanitized JUnit export; never retain pytest diagnostics."""

import base64
import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

PROFILES = frozenset(
    {
        "unit",
        "workers",
        "workers-task-checks",
        "backend-current",
        "backend-golden",
        "backend-clean",
        "backend-recovery",
        "backend-privacy-restore",
        "backend-task-checks",
        "backend-contributions",
        "backend-rebuilds",
        "backend-quiltt-origin",
        "backend-entry-checks",
    }
)
MAX_XML = 16 * 1024 * 1024
MAX_CLASS_NAME = 512
MAX_CASE_NAME = 2048
RECEIPT_FIELDS = {
    "schema_version",
    "profile",
    "source_commit",
    "source_digest",
    "validator_sha256",
    "xml_sha256",
    "identities_sha256",
    "cases",
    "skipped",
    "provenance",
    "strict_profile_validated",
    "diagnostics_retained",
}


def source_binding(root):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root).strip()

    revision = git("rev-parse", "HEAD").decode("ascii")
    if not re.fullmatch("[a-f0-9]{40}", revision) or git("status", "--porcelain"):
        raise ValueError("Evidence export requires a clean committed source")
    tree = git("ls-tree", "-r", "-z", "HEAD")
    return {"source_commit": revision, "source_digest": hashlib.sha256(tree).hexdigest()}


def validate_directory(directory):
    if not directory.is_absolute() or directory.resolve() != directory or directory.is_symlink():
        raise ValueError("Direct existing private evidence directory required")
    info = directory.stat()
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError("Evidence target is not a directory")
    if os.name == "posix" and (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700):
        raise ValueError("Evidence directory must be operator-owned mode0700")


def paths(directory, profile):
    if profile not in PROFILES:
        raise ValueError("Unsupported export profile")
    return directory / (profile + ".xml"), directory / (profile + ".receipt.json")


def private_write(path, value):
    descriptor = os.open(
        path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600
    )
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(value)
        stream.flush()
        os.fsync(stream.fileno())


def private_read(path, maximum):
    if path.is_symlink():
        raise ValueError("Unsafe retained evidence")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= maximum:
            raise ValueError("Unsafe retained evidence")
        if os.name == "posix" and (
            info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o600
        ):
            raise ValueError("Unsafe retained evidence custody")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            value = stream.read(maximum + 1)
        if len(value) > maximum:
            raise ValueError("Retained evidence exceeds bound")
        return value
    finally:
        os.close(descriptor)


def validator_namespace(source):
    namespace = {"__name__": "source_bound_evidence_validator"}
    exec(compile(source, "<source-bound-evidence-validator>", "exec"), namespace)
    return namespace


def timing(attributes):
    value = attributes.get("time")
    if value is None:
        return {}
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,12})?", value):
        raise ValueError("Invalid evidence timing")
    return {"time": value}


def identities(tree):
    return {(case.get("classname"), case.get("name")) for case in tree.iter("testcase")}


def validate_identity(classname, name):
    # These exact source-generated identity fields are explicitly retained.
    # Parameter IDs may contain punctuation, XML-escaped inputs and Unicode;
    # they are not restricted to metric-label syntax or rewritten/redacted.
    if (
        type(classname) is not str
        or not 0 < len(classname) <= MAX_CLASS_NAME
        or not classname.startswith(("tests.backend.unit.", "tests.backend.integration."))
        or type(name) is not str
        or not 0 < len(name) <= MAX_CASE_NAME
        or any(unicodedata.category(character) == "Cc" for character in classname + name)
    ):
        raise ValueError("Unsafe testcase identity")
    function, separator, _ = name.partition("[")
    if (
        not function.startswith("test_")
        or not function.isidentifier()
        or separator
        and not name.endswith("]")
    ):
        raise ValueError("Unsafe testcase identity")


def sanitize_report(report, profile, validator_source):
    """Validate before and after stripping. No stdout/properties ever leave here."""
    guard = validator_namespace(validator_source)
    original_counts = guard["validate"](report, profile)
    tree = ET.fromstring(report.read_bytes())
    clean = ET.Element("testsuites")
    for suite in list(tree) if tree.tag == "testsuites" else [tree]:
        attrs = {
            key: str(int(suite.attrib[key])) for key in ("tests", "errors", "failures", "skipped")
        }
        child = ET.SubElement(clean, "testsuite", {**attrs, **timing(suite.attrib)})
        for case in suite.findall("testcase"):
            classname, name = case.get("classname"), case.get("name")
            validate_identity(classname, name)
            row = ET.SubElement(
                child, "testcase", {"classname": classname, "name": name, **timing(case.attrib)}
            )
            for omitted in case.findall("skipped"):
                # Original validation already admitted only this exact exception.
                if (
                    omitted.get("type") != "pytest.skip"
                    or omitted.get("message") != guard["WORKER_REASON"]
                ):
                    raise ValueError("Unexpected evidence omission")
                ET.SubElement(row, "skipped", type="pytest.skip", message=guard["WORKER_REASON"])
    encoded = ET.tostring(clean, encoding="utf-8", xml_declaration=True)
    if not 0 < len(encoded) <= MAX_XML or identities(tree) != identities(clean):
        raise ValueError("Sanitization changed testcase identity")
    # This temporary file contains only the already-stripped document.
    with tempfile.TemporaryDirectory(prefix="sanitized-pytest-") as private:
        sanitized = Path(private) / "report.xml"
        private_write(sanitized, encoded)
        if guard["validate"](sanitized, profile) != original_counts:
            raise ValueError("Sanitization changed profile counters")
    return {
        "xml": base64.b64encode(encoded).decode("ascii"),
        "cases": original_counts[0],
        "skipped": original_counts[1],
    }


def verify_saved(root, directory, profile):
    """Verify a retained pair before using its XML as matrix evidence."""
    validate_directory(directory)
    xml, receipt = paths(directory, profile)
    encoded = private_read(xml, MAX_XML)
    metadata = json.loads(private_read(receipt, 16384))
    validator = (root / "scripts/ci-pytest-evidence.py").read_text()
    if (
        set(metadata) != RECEIPT_FIELDS
        or type(metadata.get("cases")) is not int
        or type(metadata.get("skipped")) is not int
        or metadata.get("schema_version") != 1
        or metadata.get("profile") != profile
        or metadata.get("strict_profile_validated") is not True
        or metadata.get("diagnostics_retained") is not False
        or metadata.get("provenance")
        not in {"validated_native_harness", "local_report_validated_against_checkout"}
        or any(metadata.get(key) != value for key, value in source_binding(root).items())
        or metadata.get("validator_sha256") != hashlib.sha256(validator.encode()).hexdigest()
        or metadata.get("xml_sha256") != hashlib.sha256(encoded).hexdigest()
        or metadata.get("identities_sha256")
        != hashlib.sha256(
            json.dumps(sorted(identities(ET.fromstring(encoded)))).encode()
        ).hexdigest()
    ):
        raise ValueError("Retained evidence binding mismatch")
    payload = sanitize_report(xml, profile, validator)
    if base64.b64decode(payload["xml"]) != encoded or (payload["cases"], payload["skipped"]) != (
        metadata.get("cases"),
        metadata.get("skipped"),
    ):
        raise ValueError("Retained evidence counters or sanitization changed")
    return metadata


class EvidenceExport:
    def __init__(self, root, directory, profiles):
        self.root, self.directory = root, directory
        validate_directory(directory)
        self.profiles = tuple(profiles)
        if not self.profiles or len(set(self.profiles)) != len(self.profiles):
            raise ValueError("Exact export profiles required")
        for profile in self.profiles:
            for target in paths(directory, profile):
                if target.exists() or target.is_symlink():
                    raise ValueError("Refuse to overwrite existing evidence")
        self.binding = source_binding(root)
        self.validator_source = (root / "scripts/ci-pytest-evidence.py").read_text()
        self.validator_digest = hashlib.sha256(self.validator_source.encode()).hexdigest()

    def _save(self, profile, payload, provenance):
        if profile not in self.profiles or source_binding(self.root) != self.binding:
            raise ValueError("Source or selected export profile changed")
        validate_directory(self.directory)
        if (
            set(payload) != {"xml", "cases", "skipped"}
            or type(payload["cases"]) is not int
            or type(payload["skipped"]) is not int
        ):
            raise ValueError("Unexpected sanitized evidence envelope")
        encoded = base64.b64decode(payload["xml"], validate=True)
        if not 0 < len(encoded) <= MAX_XML:
            raise ValueError("Sanitized evidence exceeds bound")
        # Validate what reached the host too, including counts/identities.
        with tempfile.TemporaryDirectory(prefix="validate-export-", dir=self.directory) as private:
            report = Path(private) / "report.xml"
            private_write(report, encoded)
            repeated = sanitize_report(report, profile, self.validator_source)
        if repeated != payload:
            raise ValueError("Sanitized evidence changed during transport")
        xml, receipt = paths(self.directory, profile)
        metadata = {
            "schema_version": 1,
            "profile": profile,
            **self.binding,
            "validator_sha256": self.validator_digest,
            "xml_sha256": hashlib.sha256(encoded).hexdigest(),
            "identities_sha256": hashlib.sha256(
                json.dumps(sorted(identities(ET.fromstring(encoded)))).encode()
            ).hexdigest(),
            "cases": payload["cases"],
            "skipped": payload["skipped"],
            "provenance": provenance,
            "strict_profile_validated": True,
            "diagnostics_retained": False,
        }
        private_write(xml, encoded)
        private_write(receipt, json.dumps(metadata, sort_keys=True).encode())
        verify_saved(self.root, self.directory, profile)

    def from_runner(self, compose, profile):
        """Call ONLY after the harness's original strict profile check succeeded."""
        helper_source = Path(__file__).read_text()
        program = (
            "import json,hashlib;from pathlib import Path;namespace={'__name__':'evidence_export'};"
            + "exec(compile("
            + repr(helper_source)
            + ",'<source-bound-export>','exec'),namespace);"
            + "source=Path('/app/scripts/ci-pytest-evidence.py').read_text();"
            + "assert hashlib.sha256(source.encode()).hexdigest()=="
            + repr(self.validator_digest)
            + ";"
            + "result=namespace['sanitize_report'](Path('/tmp/ci-pytest.xml'),"
            + repr(profile)
            + ",source);"
            + "print(json.dumps(result))"
        )
        # No raw pytest XML or assertion/SQL diagnostics cross this boundary.
        raw = compose("exec", "-T", "runner", "python", "-c", program, timeout=30)
        if len(raw) > MAX_XML * 2:
            raise ValueError("Export transport exceeds bound")
        self._save(profile, json.loads(raw), "validated_native_harness")

    def from_local(self, report, profile):
        """Root's owned unit pipeline may call this after its exact source proof.

        This labels validation against the checkout, never proves an arbitrary
        old report's execution revision. Retain the pipeline's source proof too.
        """
        payload = sanitize_report(report, profile, self.validator_source)
        self._save(profile, payload, "local_report_validated_against_checkout")
