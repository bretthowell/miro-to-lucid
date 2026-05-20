---
id: BACKLOG-002
title: Wasted line ID allocation in translator
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - translator/core.py:308
  - translator/core.py:369
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`_translate_connector` constructs a `LucidLine` with `id=stable_lucid_id("line", connector.id)`. Immediately after the function returns in `translate_board`, the caller does `line.id = _allocate_lucid_id("line", connector.id, used_ids)`, overwriting the first ID. The first allocation is dead work and the per-connector `stable_lucid_id` call is wasted CPU on large boards.

## Proposed change

In `_translate_connector`, drop the `id=stable_lucid_id(...)` keyword (pass `id=""` or refactor `LucidLine` to allow a missing id) and rely on the caller's `_allocate_lucid_id` to set the final id. The shape path already does this implicitly.

## Notes

No behavior change; pure cleanup. Add a test that confirms the final ID still flows through `_allocate_lucid_id` (collision rebranching) after the change.
