---
id: BACKLOG-031
title: Runtime state (log, PID, .env, .migration-runs/) all live inside project_root
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: 1.1.0 RC3 local test (PermissionError on staged copy)
location:
  - skills/miro-to-lucid/scripts/start_server.py:82-105
  - config.py:MIGRATION_RUNS_DIR
  - web/server.py (project-root-relative paths)
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

All runtime state - `.env`, `.migration-runs/`, `.miro-to-lucid-server.log`, `.miro-to-lucid-server.pid` - is written inside `project_root` (the directory containing `web/server.py` and `main.py`). When `project_root` is a developer checkout or a normal-permissions install, this is fine. When it is a staged copy produced by an agent in coach mode (Cowork's deliverables mount preserves restrictive sandbox file modes), writes fail with `PermissionError`.

The RC4 hotfix addresses the most common symptom two ways: (1) the SKILL.md staging contract now requires `chmod -R u+w` on the destination after staging, and (2) `start_server.py` catches the `PermissionError` on the log file and prints a recovery message pointing at the chmod. Both treat the symptom.

The underlying structural issue is that the project source and the user's runtime state are conflated into the same directory. They serve different roles:

- **Project source**: read-only artifacts (Python modules, `requirements.txt`, tests, web SPA, docs).
- **Runtime state**: user data (`.env` credentials, `.migration-runs/` archives, log, PID).

A staged source can legitimately be read-only without breaking anything if the runtime state lives elsewhere.

## Proposed change

Refactor to support two paths:

- `--project-root` (existing): where the server source lives. Read-only is acceptable.
- `--state-dir` (new, default `~/.miro-to-lucid/state/<short-hash-of-project-root>/`): where `.env`, `.migration-runs/`, log, and PID live. Always user-writable. Keyed by a short hash of `project_root` so multiple installs do not collide.

Update:

- `start_server.py`: write log + PID into `state_dir` instead of `project_root`.
- `stop_server.py`, `server_status.py`: read PID from `state_dir`.
- `config.py`: resolve `.env` and `MIGRATION_RUNS_DIR` relative to `state_dir`, not `project_root`.
- `web/server.py` and downstream consumers: pass `state_dir` through where applicable.
- `run.py`: surface a `--state-dir` flag (default the new hash-keyed path) and pass through to `start_server.py`.
- Migration path for existing 1.0.0 installs: detect a legacy `.env` or `.migration-runs/` in `project_root` and either copy them into the new `state_dir` on first run (with the user's consent) or fall back to the legacy location for that install.
- SKILL.md `## State-Aware Setup` updated to check the new `state_dir` for `.env` presence (presence-only inspection, as before).

This is a substantial refactor with backward-compatibility considerations and tests across multiple modules. Defer to a 1.2.x cycle rather than rushing into 1.1.0.

## Notes

The chmod hotfix in RC4 unblocks the immediate failure. This BACKLOG entry tracks the deeper fix that makes the chmod step unnecessary by design. If a future harness's bridge cannot be made writable (e.g., a hard sandbox boundary), this refactor is the only path to running the tool against a read-only staged source.

Related but distinct from BACKLOG-016 (replay loader memory safety) and BACKLOG-019 (config update payload validation); does not depend on either.
