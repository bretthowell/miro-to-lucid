---
id: BACKLOG-018
title: Run-ID validation differs between GET and POST routes
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/server.py:_route_get
  - web/server.py:_safe_run_id
  - web/run_index.py:296
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

POST routes validate run-ID at the request boundary with `_safe_run_id` (e.g. `generate`, `upload`, `verify_upload`, `trash_previous`). GET routes rely on `get_run` in `web/run_index.py` to reject empty/"."/".." at the index layer. Same defensive coverage today, but two enforcement points means a future refactor can drift one and not the other.

## Proposed change

Add `_safe_run_id` (or a shared `_validate_run_id_or_404` helper) at the GET route boundary as well, calling it before reaching `service.get_run`. Keep the `get_run` check as defense-in-depth.

## Notes

Pure refactor; no observable behavior change for well-formed clients. Consider extracting both into a small `web/route_guards.py` if more cross-cutting checks appear later.
