---
id: BACKLOG-020
title: list_boards runs Miro pagination inline in the request thread
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/server.py:list_boards
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`WebService.list_boards` calls `MiroClient.list_boards()` synchronously inside the GET handler. Workspaces with many boards trigger several pagination round-trips to Miro, blocking the HTTP response for seconds and freezing the SPA's "Connecting"/"Loading" state until the call returns. `ThreadingHTTPServer` prevents other requests from blocking, but the user has no feedback.

## Proposed change

Either:

1. Convert `list_boards` to a JobManager job (matching `acquire`/`upload` patterns) and have the SPA poll `/api/jobs/<id>` for completion; or
2. Keep it inline and document the trade-off in the API contract and SPA copy.

Option 1 is the consistent choice but adds UI complexity. Option 2 may be enough if real-world workspaces are small.

## Notes

Measure first. If 95th-percentile real workspaces complete in under 2 seconds, accept the synchronous behavior. Otherwise convert to a job.
