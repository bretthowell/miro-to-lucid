#!/usr/bin/env python3
"""Stop a Miro-to-Lucid web console started by start_server.py."""

from __future__ import annotations

import argparse
import json
import os
import signal
import time
from pathlib import Path


PID_FILE = ".miro-to-lucid-server.pid"


def skill_root() -> Path:
    return Path(__file__).resolve().parents[1]


def default_project_root() -> Path:
    cwd = Path.cwd()
    if (cwd / "web" / "server.py").exists() and (cwd / "main.py").exists():
        return cwd
    return skill_root() / "references" / "source"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stop the Miro-to-Lucid localhost web console.")
    parser.add_argument("--project-root", type=Path, default=default_project_root(), help="Project root containing the PID file.")
    return parser.parse_args()


def process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def main() -> int:
    args = parse_args()
    project_root = args.project_root.resolve()
    pid_path = project_root / PID_FILE
    if not pid_path.exists():
        print(f"No PID file found: {pid_path}")
        return 0

    data = json.loads(pid_path.read_text(encoding="utf-8"))
    pid = int(data["pid"])
    if not process_alive(pid):
        pid_path.unlink(missing_ok=True)
        print(f"Removed stale PID file: {pid_path}")
        return 0

    os.kill(pid, signal.SIGTERM)
    deadline = time.time() + 8
    while time.time() < deadline:
        if not process_alive(pid):
            pid_path.unlink(missing_ok=True)
            print(f"Stopped server process {pid}.")
            return 0
        time.sleep(0.25)

    print(f"Process {pid} did not stop after SIGTERM. Inspect it before forcing shutdown.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
