---
id: BACKLOG-012
title: Full Python traceback embedded in job error JSON response
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/jobs.py:138-144
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

On unexpected exceptions inside a job, `_run` sets `job.error["details"]["traceback"] = traceback.format_exc(limit=5)`. The traceback is then serialized into the job-state JSON and surfaced through the API. For a single-user local tool this aids debugging, but it embeds absolute filesystem paths, library version strings, and any expression repr in the offending frame. A user pasting the JSON into an issue or chat would copy that surface area along with it.

## Proposed change

Gate the traceback behind a `WEB_DEBUG` (or equivalent) env var, defaulting to off. With the flag off, emit only `code`/`message`/`recoverable`. Write the full traceback to a per-run log file under `.migration-runs/<run-id>/` (or a server log) for local inspection.

## Notes

Related to the SECURITY.md residual-risk language about run-archive contents. Keeping the traceback off the wire by default makes the residual risk narrower.
