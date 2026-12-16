"""Browser-only POST transport diagnostic. No issuer, portal or third-party calls."""

import datetime
import json
import subprocess
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec


def temporary_tls():
    key = ec.generate_private_key(ec.SECP256R1())
    now = datetime.datetime.now(datetime.UTC)
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "broker.invalid")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=1))
        .not_valid_after(now + datetime.timedelta(minutes=5))
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.DNSName(host) for host in ("broker.invalid", "apple.invalid")]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    return {
        "cert": cert.public_bytes(serialization.Encoding.PEM).decode(),
        "key": key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ).decode(),
    }


if __name__ == "__main__":
    result = subprocess.run(
        ["node", "tests/apple-post.mjs"],
        cwd=Path(__file__).resolve().parents[1] / "apps/web",
        input=json.dumps(temporary_tls()),
        capture_output=True,
        text=True,
        timeout=90,
    )
    if result.returncode or result.stdout.strip() != "APPLE_POST_BROWSER_OK":
        raise SystemExit("Browser transport failed. No issuer integration asserted.")
    print("APPLE_POST_BROWSER_OK")
