---
id: BACKLOG-036
title: Add run.py --stop and run.py --status
category: feature
status: open
discovered_at_utc: 2026-05-21T00:00:00Z
discovered_by: 1.1.0 RC5 local smoke test
location:
  - skills/miro-to-lucid/run.py
  - skills/miro-to-lucid/scripts/stop_server.py
  - skills/miro-to-lucid/scripts/server_status.py
github_issue: null
applies_to_versions: ">=1.1.0"
---

## Problem

The user-facing startup flow intentionally teaches one path: `<skill-base-dir>/run.py`. Stopping or checking the server currently requires the user or agent to construct sibling script paths:

```bash
python3 "<skill-base-dir>/scripts/stop_server.py"
python3 "<skill-base-dir>/scripts/server_status.py"
```

That is workable for a developer, but it is unnecessary friction for non-developer users and contradicts the "one path" design that made `run.py` valuable.

## Proposed change

Add `run.py --stop` and `run.py --status` flags. Internally they can delegate to `scripts/stop_server.py` and `scripts/server_status.py`, or those scripts can be refactored to expose a small shared Python API.

The user-facing shape becomes:

```bash
python3 "<skill-base-dir>/run.py" --open-browser
python3 "<skill-base-dir>/run.py" --status
python3 "<skill-base-dir>/run.py" --stop
```

## Notes

Pairs with BACKLOG-030 (`Server already responding` UX). Do not add auto-restart behavior as a side effect; stop and status should remain explicit actions.
