#!/usr/bin/env python3
"""Check the local Miro-to-Lucid web console."""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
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
    parser = argparse.ArgumentParser(description="Check the Miro-to-Lucid localhost web console.")
    parser.add_argument("--project-root", type=Path, default=default_project_root(), help="Project root containing the PID file.")
    parser.add_argument("--port", type=int, default=8765, help="Localhost port.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    project_root = args.project_root.resolve()
    pid_path = project_root / PID_FILE
    if pid_path.exists():
        print(f"PID file: {pid_path}")
        print(pid_path.read_text(encoding="utf-8").strip())
    else:
        print(f"PID file: missing at {pid_path}")

    url = f"http://localhost:{args.port}/api/state"
    try:
        with urllib.request.urlopen(url, timeout=2.5) as response:
            state = json.loads(response.read().decode("utf-8"))
    except (OSError, urllib.error.URLError) as exc:
        print(f"Server not responding at {url}: {exc}")
        return 1

    server = state.get("server", {})
    connections = state.get("connections", {})
    storage = state.get("storage", {})
    print(f"Server: {server.get('base_url', 'unknown')}")
    print(f"Miro: {connections.get('miro', {}).get('status', 'unknown')}")
    print(f"Lucid: {connections.get('lucid', {}).get('status', 'unknown')}")
    print(f"Runs: {storage.get('run_count', 0)}")
    print(f"Latest run: {storage.get('latest_run_id') or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
