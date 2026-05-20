---
id: BACKLOG-007
title: Image URL redirect rewrite is a literal substring swap
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - miro/extractor.py:50
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`fetch_url = str(image_url).replace("redirect=false", "redirect=true")` is a literal substring rewrite. URLs that use `redirect=False` (capital F), omit the parameter, already have `redirect=true`, or use different parameter spelling are unaffected. The cache may then silently fall through with whatever Miro returns by default.

## Proposed change

Either:

1. Parse with `urllib.parse.urlparse` + `parse_qs`, set `redirect=true` deterministically, and re-encode via `urlencode`; or
2. Accept the best-effort behavior explicitly and add a code comment naming the limitation.

## Notes

Coupled to BACKLOG-015 (the same function mutates the input MiroItem). Worth resolving both at once if the extractor is refactored.
