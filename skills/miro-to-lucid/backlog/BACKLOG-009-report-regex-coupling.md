---
id: BACKLOG-009
title: Run-summary parser relies on regexes against the text migration report
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/run_index.py:75-78
  - migration_report.py
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`_parse_report` extracts `pass_count`, `warn_count`, `fail_count` by running `^\[FAIL\]`, `^\[WARN\]`, `^\[PASS\]` regexes against the rendered text report. The text format is owned in one module today, but any change to that format (lowercase tags, ANSI color prefixes, alternate severity wording) will silently degrade run summaries to "no failures."

## Proposed change

Have `format_migration_report` also write a structured `report.json` alongside the human report. `web/run_index._parse_report` then reads the JSON and uses the text file only when the JSON is missing (legacy archives).

## Notes

Adds a new artifact under each `.migration-runs/<run-id>/`. The schema is small (counts + a per-class list). Coordinate the change with `summarize_run` and any downstream agents that scrape the text report.
