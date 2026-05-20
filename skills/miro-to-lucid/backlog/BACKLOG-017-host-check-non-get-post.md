---
id: BACKLOG-017
title: Host header validation only runs on GET and POST handlers
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/server.py
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

Only `do_GET` and `do_POST` are overridden on `WebRequestHandler`. Other HTTP verbs (`DELETE`, `PUT`, `PATCH`, `HEAD`, `OPTIONS`) fall through to `BaseHTTPRequestHandler`'s default path, which emits a 501 without ever calling `_check_host`. The strict bind-host pin (`validate_bind_host` forces `localhost`) makes this moot for real attackers, but it breaks the "every request validates Host" invariant the codebase otherwise enforces.

## Proposed change

Either:

1. Override `handle_one_request` to call `_check_host()` once before dispatch; or
2. Add explicit `do_DELETE`/`do_PUT`/`do_PATCH`/`do_HEAD`/`do_OPTIONS` methods that run `_check_host()` and return 405.

Option 1 is the smallest change.

## Notes

Document the invariant in `web/security.py` or in the request handler docstring so future contributors do not re-introduce the gap.
