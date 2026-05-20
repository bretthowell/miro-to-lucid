---
id: BACKLOG-004
title: Malformed env values surface as raw ValueError from load_config
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - config.py:50-61
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`_int_env` and `_float_env` call `int(value)` / `float(value)` directly. A malformed env entry like `OAUTH_REDIRECT_PORT=abc` raises an uncontextualized `ValueError` that propagates out of `load_config`. First-run users see a stack trace rather than a message naming the offending key and file.

## Proposed change

Wrap the conversion in `try/except ValueError` inside each helper and raise `ConfigurationError(f"{key}={value!r} is not a valid integer (in {env_file_path})")` (analogous for float). Import `ConfigurationError` from `errors`.

## Notes

Surfaces only on misconfigured `.env` or env-var inputs. Combine with a single test that asserts the friendly error type and message.
