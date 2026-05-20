---
id: BACKLOG-005
title: OAuth callback server leaks raw OSError on port conflict
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - auth/local_server.py:115
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`HTTPServer((self.host, self.port), Handler)` raises a raw `OSError: [Errno 48] Address already in use` if the port is occupied (another instance, dev server, or stale listener). The user sees a Python traceback instead of an actionable message.

## Proposed change

Wrap the `HTTPServer(...)` call in `try/except OSError as exc:` and re-raise as `OAuthError(f"Local OAuth callback port {self.port} is already in use. Stop the other process or choose a different OAUTH_REDIRECT_PORT.") from exc`.

## Notes

Equally relevant for `web/server.py`'s `LocalWebServer` startup, though that path already has a wrapper layer via `start_server.py`. Consider mirroring the message there for consistency.
