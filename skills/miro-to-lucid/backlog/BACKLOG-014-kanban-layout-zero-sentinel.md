---
id: BACKLOG-014
title: Kanban card layout uses (0,0) as a "not yet positioned" sentinel
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - translator/core.py:258
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`_layout_kanban_cards` selects cards to re-flow with:

```python
item.position.x == 0 and item.position.y == 0
```

A legitimately origin-positioned card (a user explicitly placing one card on the canvas origin) trips this sentinel and gets re-laid-out alongside the unpositioned ones. Float-equality on coordinates returned from an API is fragile in general.

## Proposed change

Either:

1. Carry an explicit `has_explicit_position` flag through `MiroItem`/`MiroPosition`, set by the extractor when Miro returns a position field; or
2. Use `Optional[MiroPosition]` (None for "unset") on `MiroItem` and have downstream consumers treat None as "needs layout."

The first option is less invasive and preserves the current default-position behavior.

## Notes

Real Kanban boards are very unlikely to hit this, but it is a coordinate-equality landmine that will eventually surprise someone.
