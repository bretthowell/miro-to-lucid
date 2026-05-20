---
id: BACKLOG-001
title: Local secrets variable shadows stdlib module in save_config_update
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/state.py:134
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

Inside `save_config_update`, the local variable `secrets = payload.get("secrets") ...` shadows the `import secrets` at the top of `web/state.py`. The function does not currently call into the stdlib `secrets` module, so there is no live bug, but any future addition such as `secrets.token_urlsafe(...)` inside this scope will resolve to a `dict.token_urlsafe` and raise `AttributeError` or behave unexpectedly.

## Proposed change

Rename the local from `secrets` to `secret_values`. Single-line edit.

## Notes

Surfaces only on a closer read; static analysis tooling (e.g. ruff `A001`/`A002`) would also flag this. Safe to defer but trivially fixable.
