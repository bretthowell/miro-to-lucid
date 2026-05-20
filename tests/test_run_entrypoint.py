"""Tests for skills/miro-to-lucid/run.py - the user-facing entry point.

These tests load run.py as a module by file path (since the script lives at
the skill root, not under a Python package). They exercise the self-location
primitives and the dependency-check / install logic without actually shelling
pip or starting a server.
"""
from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


REPO_ROOT = Path(__file__).resolve().parents[1]
RUN_PY = REPO_ROOT / "skills" / "miro-to-lucid" / "run.py"


def _load_run_module():
    spec = importlib.util.spec_from_file_location("miro_to_lucid_run", RUN_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_run_py_exists_at_skill_root():
    """run.py must live at the skill root next to SKILL.md, not under scripts/.

    It is the user's entry point, not the agent's. The skill-conformance
    contract puts it at the top level so the user only ever names one path.
    """
    assert RUN_PY.is_file(), f"run.py not found at {RUN_PY}"
    skill_md = RUN_PY.parent / "SKILL.md"
    assert skill_md.is_file(), "run.py and SKILL.md must sit at the same level"


def test_self_location_resolves_skill_and_project_roots():
    run = _load_run_module()
    assert run.skill_root() == RUN_PY.parent
    assert run.project_root() == RUN_PY.parent / "references" / "source"


def test_self_location_finds_requirements_and_start_server():
    run = _load_run_module()
    assert run.requirements_path() == (
        RUN_PY.parent / "references" / "source" / "requirements.txt"
    )
    assert run.start_server_script() == RUN_PY.parent / "scripts" / "start_server.py"


def test_runtime_imports_ok_returns_true_when_imports_succeed():
    run = _load_run_module()
    completed = SimpleNamespace(returncode=0)
    with mock.patch.object(subprocess, "run", return_value=completed) as runner:
        assert run.runtime_imports_ok("/usr/bin/python3") is True
    runner.assert_called_once()
    cmd = runner.call_args.args[0]
    assert cmd[:2] == ["/usr/bin/python3", "-c"]
    assert "import requests" in cmd[2]
    assert "dotenv" in cmd[2]


def test_runtime_imports_ok_returns_false_on_missing_module():
    run = _load_run_module()
    failed = SimpleNamespace(returncode=1)
    with mock.patch.object(subprocess, "run", return_value=failed):
        assert run.runtime_imports_ok("/usr/bin/python3") is False


def test_install_runtime_deps_shells_pip_install_user_with_requirements_path():
    run = _load_run_module()
    completed = SimpleNamespace(returncode=0, stdout="", stderr="")
    with mock.patch.object(subprocess, "run", return_value=completed) as runner:
        rc = run.install_runtime_deps("/usr/bin/python3")
    assert rc == 0
    runner.assert_called_once()
    cmd = runner.call_args.args[0]
    assert cmd[0] == "/usr/bin/python3"
    assert cmd[1:6] == ["-m", "pip", "install", "--user", "-r"]
    assert "--upgrade" not in cmd
    assert "sudo" not in cmd
    requirements_arg = Path(cmd[6])
    assert requirements_arg.name == "requirements.txt"
    assert requirements_arg.parent.name == "source"
    # New: confirm we capture output so the function can inspect stderr for
    # PEP 668 detection on failure paths.
    assert runner.call_args.kwargs.get("capture_output") is True
    assert runner.call_args.kwargs.get("text") is True


def test_install_runtime_deps_retries_with_break_system_packages_on_pep668():
    """Modern macOS Python with PEP 668 enforcement triggers a single retry."""
    run = _load_run_module()
    first_attempt = SimpleNamespace(
        returncode=1,
        stdout="",
        stderr=(
            "error: externally-managed-environment\n"
            "This environment is externally managed."
        ),
    )
    retry_attempt = SimpleNamespace(returncode=0, stdout="", stderr="")
    with mock.patch.object(
        subprocess, "run", side_effect=[first_attempt, retry_attempt]
    ) as runner:
        rc = run.install_runtime_deps("/usr/bin/python3")
    assert rc == 0
    assert runner.call_count == 2
    first_cmd = runner.call_args_list[0].args[0]
    second_cmd = runner.call_args_list[1].args[0]
    assert "--break-system-packages" not in first_cmd
    assert "--break-system-packages" in second_cmd
    # The retry must be the original command plus --break-system-packages.
    assert second_cmd[: len(first_cmd)] == first_cmd


def test_install_runtime_deps_does_not_retry_on_non_pep668_failure():
    """Non-PEP-668 errors (e.g., Homebrew --user disabled) are returned without retry."""
    run = _load_run_module()
    failure = SimpleNamespace(
        returncode=1,
        stdout="",
        stderr=(
            "ERROR: Can not perform a '--user' install. "
            "User site-packages are not visible in this virtualenv."
        ),
    )
    with mock.patch.object(subprocess, "run", return_value=failure) as runner:
        rc = run.install_runtime_deps("/usr/bin/python3")
    assert rc == 1
    assert runner.call_count == 1  # no retry
    cmd = runner.call_args.args[0]
    assert "--break-system-packages" not in cmd


def test_install_runtime_deps_returns_nonzero_when_requirements_missing(tmp_path, monkeypatch):
    run = _load_run_module()
    monkeypatch.setattr(run, "requirements_path", lambda: tmp_path / "missing.txt")
    rc = run.install_runtime_deps("/usr/bin/python3")
    assert rc == 2


def test_parse_args_defaults():
    run = _load_run_module()
    args = run.parse_args([])
    assert args.port == 8765
    assert args.open_browser is False
    assert args.skip_install is False
    assert args.env_file == ".env"


def test_parse_args_overrides():
    run = _load_run_module()
    args = run.parse_args(
        [
            "--port", "9090",
            "--open-browser",
            "--skip-install",
            "--python", "/opt/bin/python3",
            "--env-file", "/tmp/custom.env",
        ]
    )
    assert args.port == 9090
    assert args.open_browser is True
    assert args.skip_install is True
    assert args.python == "/opt/bin/python3"
    assert args.env_file == "/tmp/custom.env"
