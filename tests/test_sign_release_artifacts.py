from __future__ import annotations

import pytest

from scripts import sign_release_artifacts


def test_require_openssl_reports_missing_binary(monkeypatch):
    monkeypatch.setattr(sign_release_artifacts.shutil, "which", lambda name: None)

    with pytest.raises(SystemExit) as exc:
        sign_release_artifacts.require_openssl()

    assert "openssl not found on PATH" in str(exc.value)


def test_require_openssl_returns_resolved_binary(monkeypatch):
    monkeypatch.setattr(sign_release_artifacts.shutil, "which", lambda name: "/usr/bin/openssl")

    assert sign_release_artifacts.require_openssl() == "/usr/bin/openssl"
