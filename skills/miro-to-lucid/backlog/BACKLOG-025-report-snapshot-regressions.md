---
id: BACKLOG-025
title: Snapshot fidelity reports for fixture runs
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
location:
  - docs/development/phase-004-future-roadmap.md:24
  - migration_report.py
  - tests/test_main_cli.py
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

The roadmap proposes fixture-level report snapshots so fidelity regressions are
visible in pull requests. Reports are generated and checked in tests today, but
there is no per-fixture snapshot contract for warning categories and summary
counts.

## Proposed change

Add stable report snapshots for curated replay fixtures, normalizing paths and
timestamps before comparison.

## Notes

Keep snapshots compact. Avoid including private run paths, provider URLs, or
customer board text.
