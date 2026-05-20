---
id: BACKLOG-006
title: Non-numeric Content-Length produces HTTP 500 instead of 400
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/server.py:664-668
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`_read_json` does `int(self.headers.get("Content-Length") or "0")`. A client sending `Content-Length: abc` triggers a `ValueError` that escapes `_read_json` and is caught by the generic `except Exception` branch in `do_POST`, surfacing as HTTP 500 with the message in plain text. This is misclassified — bad client input should be 400.

## Proposed change

Either catch `ValueError` inside `_read_json` and return an empty dict + a "bad content length" signal, or add `except ValueError` to the `do_POST` chain alongside `json.JSONDecodeError` and emit a 400 `invalid_content_length` error.

## Notes

Browsers and the bundled SPA always send valid Content-Length, so this is only reached by hand-crafted requests. Still worth fixing for clean API semantics and for any future scripted clients.
