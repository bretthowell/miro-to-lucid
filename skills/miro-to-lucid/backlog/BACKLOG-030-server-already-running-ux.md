---
id: BACKLOG-030
title: start_server.py "Server already responding" message is ambiguous for non-developers
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: 1.1.0 RC3 local test
location:
  - skills/miro-to-lucid/scripts/start_server.py:60-65
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

When the user runs `run.py` (or `start_server.py` directly) and a previous instance of the console is already responding on the requested port, the script prints only:

```
Server already responding: http://localhost:8765/
```

...and exits 0. For a developer this is fine - the server is up, the browser will open. For a non-developer this reads as either "did it fail?" or "is this the server I want or someone else's?"

The user's 1.1.0 RC3 local test hit this immediately after a prior server instance was still running from an earlier session. They eventually used `pkill` to clean it up before continuing, but the experience was opaque.

## Proposed change

Two minimal improvements to the existing branch in `start_server.py`:

1. Make the message explicit about the situation:

   ```
   A miro-to-lucid console is already running on http://localhost:8765/.
   - If this is your previous session, continue using it in your browser.
   - To restart it cleanly: python3 <skill-base-dir>/scripts/stop_server.py
     then re-run this command.
   - The existing server's PID file (if present): <pid-path>
   ```

2. Optionally add a `--restart` flag to `start_server.py` (and surface it through `run.py`) that politely stops the existing server first if the user opts in. **Do not** make this default behavior - restart is destructive of any in-flight migration runs the existing server is holding. Explicit opt-in only.

Do **not** auto-pick a different port. OAuth callback URLs in the user's Miro and Lucid dev apps are bound to a specific port; picking a different port silently breaks OAuth.

## Notes

Defer until at least RC5 or a 1.1.x patch. The 1.1.0 ship-blockers were the path-discovery bug and the PermissionError; this is UX polish on a non-error path. Worth doing before broader 1.1.0 rollout, but not part of the RC4 hot-fix.

Per-user friction is small (run `pkill` or `stop_server.py` manually); per-non-developer friction is larger because they may not know either of those is the right move.
