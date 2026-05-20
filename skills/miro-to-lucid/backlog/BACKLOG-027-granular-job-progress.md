---
id: BACKLOG-027
title: Add granular progress for long-running jobs
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
location:
  - docs/development/design-inputs/phase-003-designer-handoff.md:12-13
  - web/jobs.py:27-33
  - web/server.py:321-454
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

The job model supports progress lines, but acquire/generate/upload work emits
coarse milestones. Large boards with many items or images need visible counts or
byte progress so the web console does not look stalled.

## Proposed change

Extend job progress with structured current/total units for long operations,
especially board pagination, image caching, package generation, and upload.

## Notes

Keep text progress for compatibility with the current UI, but add structured
fields the UI can render as a progress bar or counter.
