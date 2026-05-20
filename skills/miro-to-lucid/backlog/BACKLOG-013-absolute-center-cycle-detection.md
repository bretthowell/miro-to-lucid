---
id: BACKLOG-013
title: Translator parent-chain recursion has no cycle detection
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - translator/core.py:205-227
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`_absolute_center` recurses up through `parent_id` chains, memoizing in `cache`. The cache short-circuits a node only after its value is computed, so a cycle (A→B→A) is detected only by Python's recursion limit and surfaces as `RecursionError`. Real Miro boards do not produce cycles, but malformed replay JSON (which is user-controlled file input during development and testing) can.

## Proposed change

Track a `pending: Set[str]` during recursion. Before recursing into a parent, check `if parent.id in pending:` and on hit, append a warning to the surrounding `warnings` list (or to `MiroBoardModel.warnings`) and return the item's own position as a graceful fallback. Add `pending.discard(item.id)` after the cache write.

## Notes

Add a regression test using a hand-crafted replay fixture with a parent cycle. Should produce a warning and complete, not crash.
