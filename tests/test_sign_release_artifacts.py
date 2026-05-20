from __future__ import annotations

import pytest

from scripts import sign_release_artifacts


def _write(path, content="content\n"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_require_openssl_reports_missing_binary(monkeypatch):
    monkeypatch.setattr(sign_release_artifacts.shutil, "which", lambda name: None)

    with pytest.raises(SystemExit) as exc:
        sign_release_artifacts.require_openssl()

    assert "openssl not found on PATH" in str(exc.value)


def test_require_openssl_returns_resolved_binary(monkeypatch):
    monkeypatch.setattr(sign_release_artifacts.shutil, "which", lambda name: "/usr/bin/openssl")

    assert sign_release_artifacts.require_openssl() == "/usr/bin/openssl"


def test_sign_checksums_does_not_leave_signature_on_failure(tmp_path, monkeypatch):
    checksums_path = tmp_path / "release.SHA256SUMS"
    private_key = tmp_path / "private.pem"
    signature_path = checksums_path.with_name(checksums_path.name + ".sig")
    _write(checksums_path)
    _write(private_key)
    _write(signature_path, "previous signature\n")

    def fail(command):
        pending_path = command[command.index("-out") + 1]
        _write(tmp_path / pending_path, "")
        raise sign_release_artifacts.subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(sign_release_artifacts, "run", fail)

    with pytest.raises(sign_release_artifacts.subprocess.CalledProcessError):
        sign_release_artifacts.sign_checksums(checksums_path, private_key, "/usr/bin/openssl")

    assert signature_path.read_text(encoding="utf-8") == "previous signature\n"
    assert not checksums_path.with_name(signature_path.name + ".tmp").exists()


def test_sign_checksums_writes_signature_pointer_after_success(tmp_path, monkeypatch):
    checksums_path = tmp_path / "release.SHA256SUMS"
    private_key = tmp_path / "private.pem"
    _write(checksums_path)
    _write(private_key)

    def succeed(command):
        pending_path = command[command.index("-out") + 1]
        _write(tmp_path / pending_path, "signature\n")

    monkeypatch.setattr(sign_release_artifacts, "run", succeed)

    signature_path = sign_release_artifacts.sign_checksums(
        checksums_path, private_key, "/usr/bin/openssl"
    )

    assert signature_path.read_text(encoding="utf-8") == "signature\n"
    assert (tmp_path / "latest-miro-to-lucid-signature.txt").read_text(
        encoding="utf-8"
    ).strip() == str(signature_path)
