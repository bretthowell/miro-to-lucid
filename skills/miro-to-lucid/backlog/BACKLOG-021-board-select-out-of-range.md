---
id: BACKLOG-021
title: CLI board selection falls through to literal ID on out-of-range numeric input
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - main.py:207-215
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

```python
selected = input("Select a board number or paste a board ID: ").strip()
if selected.isdigit():
    index = int(selected) - 1
    if 0 <= index < len(boards):
        ...
        return board_id
print(f"Selected board ID: {selected}")
return selected
```

If the user types `99` and only 5 boards exist, the inner `if` is false and execution falls through to `return selected`. The string `"99"` is then treated as a literal Miro board ID, and the downstream Miro API returns a confusing 4xx with no hint that the user's numeric choice was out of range.

## Proposed change

When `selected.isdigit()` is true but the index is out of range, print a clear error and either re-prompt (CLI) or raise `MigrationError("Board number {n} is out of range; {len(boards)} boards listed.")`.

## Notes

The web console does not have this problem because it sends a real board ID. CLI-only fix.
