---
id: BACKLOG-015
title: Image asset caching mutates MiroItem.raw and MiroItem.data in place
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - miro/extractor.py:62-67
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`_cache_image_assets` mutates `item.raw["data"]` and `item.data["imageRef"]` on the input `MiroItem`. This couples extraction ordering tightly to caching ordering: running extraction twice on the same item, or sharing an item between two boards (such as a synthetic chunk in a chunked migration), sees post-cache data on the second pass.

## Proposed change

Either:

1. Return a new `MiroItem` with the updated `data`/`raw` fields and have `extract_board` substitute it back into the items list; or
2. Build a side-table of `{item_id: image_ref}` that the snapshot writer (`write_source_snapshot`) and downstream translators consume without modifying the model.

Option 2 keeps the model immutable-ish and is the cleaner long-term approach.

## Notes

Pairs with BACKLOG-007 (the same function's URL rewrite). A single PR can address both.
