---
id: BACKLOG-022
title: User-saved OAuth redirect port is silently overridden by the running server's port
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/server.py:post_config
  - web/server.py:start_oauth
  - web/server.py:run_server
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

Several call sites unconditionally rewrite `oauth_redirect_host="localhost"` and `oauth_redirect_port=self.state.port` on the in-memory config (`post_config`, `start_oauth`, `run_server`'s final `replace`). The override is the correct safety behavior — OAuth callbacks must hit the actually-running port — but a port the user typed into the UI and clicked "Save" is silently dropped with no feedback. The user cannot tell whether their save took effect.

## Proposed change

Either:

1. Remove the port field from the config UI entirely, and document that the server's `--port` flag is the only knob; or
2. Add a readiness check that surfaces the override explicitly: status `warn` with detail "saved OAUTH_REDIRECT_PORT is `8080`; using running port `8765`."

Option 1 reduces UI surface; option 2 preserves it but stops surprising users.

## Notes

Touches both the SPA (`web/static/app.js`) and the readiness check list in `web/state.readiness`. Coordinate the copy.
