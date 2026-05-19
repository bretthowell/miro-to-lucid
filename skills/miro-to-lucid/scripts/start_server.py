#!/usr/bin/env python3
"""Start the local Miro-to-Lucid web console."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path


PID_FILE = ".miro-to-lucid-server.pid"


def skill_root() -> Path:
    return Path(__file__).resolve().parents[1]


def default_project_root() -> Path:
    cwd = Path.cwd()
    if (cwd / "web" / "server.py").exists() and (cwd / "main.py").exists():
        return cwd
    return skill_root() / "references" / "source"


def state_url(port: int) -> str:
    return f"http://localhost:{port}/api/state"


def is_alive(port: int) -> bool:
    try:
        with urllib.request.urlopen(state_url(port), timeout=1.5) as response:
            return response.status == 200
    except (OSError, urllib.error.URLError):
        return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Start the Miro-to-Lucid localhost web console.")
    parser.add_argument("--project-root", type=Path, default=default_project_root(), help="Project root containing web/server.py.")
    parser.add_argument("--port", type=int, default=8765, help="Localhost port.")
    parser.add_argument("--env-file", default=".env", help="Env file path relative to project root unless absolute.")
    parser.add_argument("--python", default=sys.executable, help="Python interpreter.")
    parser.add_argument("--open-browser", action="store_true", help="Open the console in the default browser after startup.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    project_root = args.project_root.resolve()
    if not (project_root / "web" / "server.py").exists():
        print(f"Project root is missing web/server.py: {project_root}", file=sys.stderr)
        return 2

    if is_alive(args.port):
        url = f"http://localhost:{args.port}/"
        print(f"Server already responding: {url}")
        if args.open_browser:
            webbrowser.open(url)
        return 0

    env_file = Path(args.env_file)
    if not env_file.is_absolute():
        env_file = project_root / env_file

    cmd = [
        args.python,
        "-m",
        "web.server",
        "--host",
        "localhost",
        "--port",
        str(args.port),
        "--env-file",
        str(env_file),
    ]
    log_path = project_root / ".miro-to-lucid-server.log"
    log_handle = log_path.open("a", encoding="utf-8")
    process = subprocess.Popen(
        cmd,
        cwd=project_root,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )

    deadline = time.time() + 8
    while time.time() < deadline:
        if process.poll() is not None:
            print(f"Server exited early with code {process.returncode}. See {log_path}", file=sys.stderr)
            return process.returncode or 1
        if is_alive(args.port):
            break
        time.sleep(0.25)

    if not is_alive(args.port):
        print(f"Server did not respond on localhost:{args.port}. See {log_path}", file=sys.stderr)
        return 1

    pid_path = project_root / PID_FILE
    pid_path.write_text(json.dumps({"pid": process.pid, "port": args.port, "project_root": str(project_root)}, indent=2), encoding="utf-8")
    url = f"http://localhost:{args.port}/"
    print(f"Started Miro-to-Lucid web console: {url}")
    print(f"PID file: {pid_path}")
    print(f"Log file: {log_path}")
    if args.open_browser:
        webbrowser.open(url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
