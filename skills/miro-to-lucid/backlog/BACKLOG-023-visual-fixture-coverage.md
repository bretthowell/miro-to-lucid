---
id: BACKLOG-023
title: Add fixture boards for each major visual class
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
location:
  - docs/development/phase-004-future-roadmap.md:21
  - tests/fixtures/miro-connector-board/
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

The roadmap calls for sanitized fixture boards covering text, sticky notes,
shapes, frames, cards, images, connectors, containers, and unsupported widgets.
The current fixture set includes a connector-focused board, but not a fixture
matrix for the rest of the translator surface.

## Proposed change

Add small sanitized replay fixtures, one per major visual class or mixed mapping
case, and wire them into local dry-run tests.

## Notes

Keep fixtures synthetic or sanitized. Do not use private board exports or run
archives.
