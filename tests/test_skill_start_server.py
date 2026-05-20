"""Tests for the skill-bundled start_server.py helper."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from unittest import mock


REPO_ROOT = Path(__file__).resolve().parents[1]
START_SERVER_PY = REPO_ROOT / "skills" / "miro-to-lucid" / "scripts" / "start_server.py"


def _load_start_server_module():
    spec = importlib.util.spec_from_file_location("miro_to_lucid_start_server", START_SERVER_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_start_server_reports_permission_error_for_unwritable_log(tmp_path, monkeypatch, capsys):
    start_server = _load_start_server_module()
    project_root = tmp_path / "project"
    web_dir = project_root / "web"
    web_dir.mkdir(parents=True)
    (web_dir / "server.py").write_text("# test placeholder\n", encoding="utf-8")

    monkeypatch.setattr(start_server, "is_alive", lambda port: False)
    monkeypatch.setattr(
        sys,
        "argv",
        ["start_server.py", "--project-root", str(project_root), "--port", "8765"],
    )

    original_open = Path.open
    log_path = project_root / ".miro-to-lucid-server.log"

    def fake_open(path: Path, *args, **kwargs):
        if path == log_path:
            raise PermissionError("read-only staged copy")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", fake_open)
    with mock.patch.object(start_server.subprocess, "Popen") as popen:
        rc = start_server.main()

    assert rc == 1
    popen.assert_not_called()
    captured = capsys.readouterr()
    assert "Cannot write log file" in captured.err
    assert str(log_path) in captured.err
    assert f"chmod -R u+w '{project_root}'" in captured.err
    assert "Bug Reporting And Escalation" in captured.err
