---
id: BACKLOG-019
title: save_config_update silently accepts malformed payloads
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - web/state.py:save_config_update
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`save_config_update` coerces a non-dict `values`, non-dict `secrets`, or non-list `clear` to empty defaults via inline `isinstance` guards. Unknown keys that do not appear in `ENV_KEYS`/`SECRET_KEYS` are dropped without notice. A malformed config-write request therefore returns a 200 with the freshly-loaded state — the caller believes the save succeeded, but nothing actually changed.

## Proposed change

Return a structured validation error when:

- `values`/`secrets`/`clear` are present but the wrong type, or
- any provided key is not recognized.

Surface the unrecognized keys back in the response so the SPA can show "these fields were not saved: …".

## Notes

Coordinate the new error shape with `web/server.py`'s `error_payload` helper and the SPA's `api()` error handler.
