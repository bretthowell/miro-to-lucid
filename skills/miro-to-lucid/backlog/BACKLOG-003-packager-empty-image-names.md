---
id: BACKLOG-003
title: Lucid packager accepts dot and dotdot image filenames
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - lucid/packager.py:33-37
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`safe_name = Path(filename).name` correctly strips path components, but `Path("..").name == ".."` and `Path(".").name == "."`. If `image_files` ever contains `..` or `.` as a key, the archive ends up with an entry literally named `images/..` or `images/.`. Lucid's importer is the consumer and bounds the impact, but a stricter check is cheap.

## Proposed change

Right after computing `safe_name`, add:

```python
if not safe_name or safe_name in {".", ".."}:
    continue
```

## Notes

Today image filenames originate from `miro/extractor._safe_asset_name`, which sanitizes via a regex. No live producer hits this, so it is purely defense-in-depth at the packaging boundary.
