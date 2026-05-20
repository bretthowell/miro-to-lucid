#!/usr/bin/env python3
"""Create or verify a detached OpenSSL signature for release checksums."""
from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def require_openssl() -> str:
    openssl = shutil.which("openssl")
    if openssl is None:
        raise SystemExit(
            "openssl not found on PATH; install OpenSSL or run this on a machine that provides it."
        )
    return openssl


def sign_checksums(checksums_path: Path, private_key: Path, openssl: str) -> Path:
    signature_path = checksums_path.with_name(checksums_path.name + ".sig")
    pending_signature_path = checksums_path.with_name(signature_path.name + ".tmp")
    try:
        run(
            [
                openssl,
                "dgst",
                "-sha256",
                "-sign",
                str(private_key),
                "-out",
                str(pending_signature_path),
                str(checksums_path),
            ]
        )
    except Exception:
        pending_signature_path.unlink(missing_ok=True)
        raise
    pending_signature_path.replace(signature_path)
    latest_signature_path = checksums_path.parent / "latest-miro-to-lucid-signature.txt"
    latest_signature_path.write_text(str(signature_path) + "\n", encoding="utf-8")
    return signature_path


def verify_signature(checksums_path: Path, signature_path: Path, public_key: Path, openssl: str) -> None:
    run(
        [
            openssl,
            "dgst",
            "-sha256",
            "-verify",
            str(public_key),
            "-signature",
            str(signature_path),
            str(checksums_path),
        ]
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sign a miro-to-lucid SHA256SUMS file with an encrypted private key."
    )
    parser.add_argument("--checksums", type=Path, required=True)
    parser.add_argument("--private-key", type=Path, required=True)
    parser.add_argument("--public-key", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    checksums_path = args.checksums.resolve()
    private_key = args.private_key.resolve()
    if not checksums_path.is_file():
        raise SystemExit(f"Checksum file not found: {checksums_path}")
    if not private_key.is_file():
        raise SystemExit(f"Private key not found: {private_key}")

    openssl = require_openssl()
    signature_path = sign_checksums(checksums_path, private_key, openssl)
    print(f"Signature: {signature_path}")
    if args.public_key is not None:
        verify_signature(checksums_path, signature_path, args.public_key.resolve(), openssl)
        print("Signature verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
