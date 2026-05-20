---
id: BACKLOG-011
title: JobManager and OAuth session registry grow without bound
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/jobs.py
  - web/server.py:116
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`JobManager._jobs` retains every job for the lifetime of the process. There is no eviction, no TTL, no max size. A long-running console (days to weeks) on an active user accumulates `Job` objects carrying `progress`, `warnings`, `result`, and — for failures — a serialized traceback.

`WebService.oauth_sessions` records `expires_at` but never enforces it. Pending sessions that never reach a callback stay in the dict indefinitely.

## Proposed change

For jobs: cap to the N most recent (e.g. 200) or evict entries whose `finished_at` is older than M hours (e.g. 24). Decide policy together with whether the UI ever shows historical jobs.

For OAuth sessions: at the top of `start_oauth` and `finish_oauth`, sweep entries whose `expires_at` is in the past and drop them.

## Notes

Pairs with BACKLOG-008 (counter collision after pruning). Pick the eviction policy before changing the counter strategy.
