---
id: BACKLOG-008
title: OAuth session ID uses len() as counter and can collide after pruning
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/server.py:152
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`session_id = f"oauth_{provider}_{...}_{len(self.oauth_sessions) + 1:03d}"`. The suffix is derived from `len(...)`. Once expired or completed sessions are pruned (see BACKLOG-011), the next new session can collide on the same numeric suffix as a previously seen one. Not a security issue — OAuth `state` still has to match — but a confusing identifier when reading logs or correlating events.

## Proposed change

Use an `itertools.count(1)` instance on `WebService`, mirroring `JobManager._counter` in `web/jobs.py`. Format the next value into the session ID instead of the live `len(...)`.

## Notes

Session IDs are not durable across process restarts; the counter can reset on each restart. Document that explicitly if any downstream tooling correlates by suffix.
