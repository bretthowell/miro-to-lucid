---
id: BACKLOG-010
title: Unused typing imports in web/server.py
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/server.py:18
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`from typing import Any, Callable, Dict, Optional` declares `Callable` and `Dict` but neither is referenced in the module.

## Proposed change

Drop the unused names from the import.

## Notes

Pure lint nit. If a project-wide ruff or flake8 configuration is ever added, this will be auto-flagged.
