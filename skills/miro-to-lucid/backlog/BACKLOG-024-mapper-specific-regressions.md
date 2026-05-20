---
id: BACKLOG-024
title: Add mapper-specific fidelity regression tests
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
location:
  - docs/development/phase-004-future-roadmap.md:22
  - translator/style_mapper.py
  - translator/core.py
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

The roadmap identifies typography, wrapping, padding, alignment, opacity, line
caps, connector joints, grouping, z-order, and parent-relative positioning as
fidelity areas that need focused mapper tests. Current coverage exercises broad
translation behavior, but these details can regress independently.

## Proposed change

Add mapper-level tests that assert the emitted Lucid JSON for each listed class,
using small synthetic Miro payloads.

## Notes

Prefer exact JSON assertions for local translator output. Human Lucid review is
still needed for renderer-specific behavior.
