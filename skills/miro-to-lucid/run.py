#!/usr/bin/env python3
"""User-facing entry point for the Miro-to-Lucid local migration tool.

This is the single command a non-developer user invokes to start the local
server. It is intentionally at the skill root (alongside SKILL.md) rather than
under scripts/, because it is the user's entry point — not the agent's.

The script self-locates via Path(__file__) and resolves every other artifact
(requirements.txt, the bundled server source, start_server.py) from there.
No environment variable, harness-specific path, or filesystem search is
required at runtime; the script always knows where it is.

Usage:
    python3 /path/to/skills/miro-to-lucid/run.py [--port 8765] [--open-browser]
        [--skip-install] [--python <interpreter>] [--env-file .env]

The agent invoking this script should help the user discover the path to
run.py once (drive mode: silent self-location; coach mode: staging from the
agent's in-sandbox source to a deterministic location on the user's machine,
or filesystem discovery as a fallback) and then anchor every subsequent
command on that path. See SKILL.md `## Starting The Server` for the runbook.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def skill_root() -> Path:
    """The directory containing this script (the installed skill root)."""
    return Path(__file__).resolve().parent


def project_root() -> Path:
    """The bundled project source the server runs against."""
    return skill_root() / "references" / "source"


def requirements_path() -> Path:
    return project_root() / "requirements.txt"


def start_server_script() -> Path:
    return skill_root() / "scripts" / "start_server.py"


def runtime_imports_ok(python: str) -> bool:
    """Return True if the runtime modules can be imported in <python>.

    Uses a try-import rather than version parsing: simpler, faster, and tests
    actual importability rather than just package presence. A package can be
    installed but broken; this catches that. Version floors documented in
    requirements.txt are advisory at this layer — pip install --upgrade is
    intentionally NOT run, because it can disturb other user environments.
    """
    check = [python, "-c", "import requests, dotenv"]
    return subprocess.run(check, capture_output=True).returncode == 0


def install_runtime_deps(python: str) -> int:
    """Install runtime deps via pip install --user -r requirements.txt.

    Idempotent — pip reports "Requirement already satisfied" and exits 0 when
    deps are present at any version. Never uses sudo. Never uses --upgrade.

    **Why --user instead of a venv:** The skill's audience includes non-
    developers for whom venv creation and activation is a real cliff. The
    decision is deliberate: --user trades isolation for ergonomics. Users
    who need stronger isolation (developers, security-conscious users, anyone
    running other Python tools that pin specific versions) should use the
    venv flow documented in main()'s install-failure message: create a venv,
    install deps there, then re-run run.py with --python <venv-bin-python>
    --skip-install. SKILL.md `## Starting The Server` "Across all three
    modes" calls this trade-off out for the agent.

    PEP 668 auto-retry (macOS-specific): Modern macOS Python distributions
    (Homebrew 3.12+, Apple-shipped Python in newer Xcode CLT) enforce PEP 668
    and refuse `pip install` outside a venv with an
    "externally-managed-environment" error. When that exact error string is
    detected in pip's output, this function retries once with
    --break-system-packages and continues. Other pip failure modes (e.g.,
    Homebrew's historical disabling of --user installs, which surfaces as
    "Can not perform a '--user' install" — a different error string) do NOT
    match the PEP 668 marker and fall through to the venv fallback message
    in main(). The narrow scope is intentional: the retry handles only the
    case it can safely auto-handle.

    Residual risk: --user + --break-system-packages is low-risk but not
    zero. Packages installed into the user-site directory are visible to
    every Python invocation using the same interpreter and may shadow
    versions other tools rely on. Users seeking stronger isolation should
    run run.py with --python <venv-bin-python> --skip-install against a
    dedicated virtualenv.
    """
    req = requirements_path()
    if not req.is_file():
        print(f"requirements.txt not found at {req}", file=sys.stderr)
        return 2
    print(f"Installing runtime dependencies from {req}...")
    print("(This may take a minute on first run; pip output appears once it finishes.)")
    base_cmd = [python, "-m", "pip", "install", "--user", "-r", str(req)]
    result = subprocess.run(base_cmd, capture_output=True, text=True)
    if result.returncode == 0:
        if result.stdout:
            print(result.stdout, end="")
        return 0
    combined = (result.stdout or "") + (result.stderr or "")
    if "externally-managed-environment" in combined:
        print(
            "Python reports an externally-managed environment (PEP 668). "
            "Retrying with --break-system-packages — this still installs "
            "only into your user-site directory, never system-wide."
        )
        retry = subprocess.run(
            base_cmd + ["--break-system-packages"], capture_output=True, text=True
        )
        if retry.stdout:
            print(retry.stdout, end="")
        if retry.returncode != 0 and retry.stderr:
            print(retry.stderr, end="", file=sys.stderr)
        return retry.returncode
    # Non-PEP-668 failure: surface the original error to the user verbatim.
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    return result.returncode


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Start the Miro-to-Lucid local migration tool.",
    )
    parser.add_argument(
        "--port", type=int, default=8765, help="Local port (default 8765)."
    )
    parser.add_argument(
        "--open-browser",
        action="store_true",
        help="Open the console in the default browser after startup.",
    )
    parser.add_argument(
        "--skip-install",
        action="store_true",
        help="Skip the dependency install check. Use only if you manage your own Python environment.",
    )
    parser.add_argument(
        "--python",
        default=sys.executable,
        help="Python interpreter to use (default: the one running this script).",
    )
    parser.add_argument(
        "--env-file",
        default=".env",
        help="Path to the env file passed through to start_server.py.",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    python = args.python

    if not args.skip_install:
        if not runtime_imports_ok(python):
            print("Runtime dependencies not importable; installing...")
            rc = install_runtime_deps(python)
            if rc != 0:
                req = requirements_path()
                print(
                    f"\nDependency install failed (exit {rc}). Two recovery options:\n"
                    f"\n1. Manual install with the system Python:\n"
                    f"   {python} -m pip install --user --break-system-packages -r {req}\n"
                    f"\n2. Use a virtualenv (cleaner, isolates from system Python):\n"
                    f"   python3 -m venv ~/.miro-to-lucid-venv\n"
                    f"   ~/.miro-to-lucid-venv/bin/python -m pip install -r {req}\n"
                    f"   Then re-run run.py with --python ~/.miro-to-lucid-venv/bin/python --skip-install\n",
                    file=sys.stderr,
                )
                return rc
            if not runtime_imports_ok(python):
                print(
                    "Dependencies installed but still not importable. This "
                    "usually means the --user install directory is not on "
                    f"sys.path for {python}. Run "
                    f"`{python} -m site --user-site` to find it, ensure it is "
                    "on PYTHONPATH, or use a virtualenv.",
                    file=sys.stderr,
                )
                return 1

    start = start_server_script()
    if not start.is_file():
        print(f"Bundled start_server.py not found at {start}", file=sys.stderr)
        return 2

    cmd = [
        python,
        str(start),
        "--project-root",
        str(project_root()),
        "--port",
        str(args.port),
        "--env-file",
        args.env_file,
        "--python",
        python,
    ]
    if args.open_browser:
        cmd.append("--open-browser")

    print(f"Starting server via {start} on port {args.port}...")
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
