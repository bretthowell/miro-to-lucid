---
id: BACKLOG-029
title: Coach-mode staging path has no automated test fixtures
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 + Plan subagent design pass (1.1.0 RC2 fix)
location:
  - skills/miro-to-lucid/SKILL.md
  - tests/test_run_entrypoint.py
github_issue: null
applies_to_versions: ">=1.1.0"
---

## Problem

The coach-mode-WITH-write-bridge staging path in SKILL.md `## Starting The Server` is implemented as agent-driven prose: the agent detects a write bridge, offers staging via the harness's structured-choice tool, copies the in-sandbox source to a deterministic location on the user's filesystem, version-reconciles on subsequent invocations, and refuses to clobber locally modified copies. None of that flow is exercised by automated tests, because:

- The write bridge is harness-specific (Cowork's outputs mount; equivalents elsewhere). Test fixtures would have to simulate the bridge.
- The version-reconcile logic lives in prose, not in a Python helper. There is no isolated unit to test.
- The "refuse to clobber locally modified copies" heuristic (find files newer than `VERSION` outside expected-to-mutate dirs) is also prose, not code.

The existing test suite (`tests/test_run_entrypoint.py`) covers `run.py`'s self-location and dep-check primitives but not the staging flow. The agent's correct execution of the staging contract relies on prose comprehension at runtime, which is not a regression-resistant surface.

## Proposed change

When the staging contract stabilizes (likely after one or two real-world coach-mode-with-bridge tests), extract the version-reconcile and local-edit-detection logic into a small helper script (e.g., `skills/miro-to-lucid/scripts/stage_source.py`) that the agent invokes. Then add `tests/test_stage_source.py` covering:

- Fresh staging into an empty target.
- Reconciling matching `VERSION` files (no-op).
- Re-staging on `VERSION` mismatch.
- Refusing to clobber a target with files newer than its `VERSION`.
- Refusing to clobber when an expected-to-mutate exclusion (`__pycache__`, `node_modules`) is bypassed by an unexpected new file outside the exclusion set.

Until the helper exists, the staging contract is tested only through real-harness integration runs.

## Notes

Defer until the staging path has been exercised in at least one real Cowork session and the contract has settled. Over-engineering before real-world use is a smell; this entry exists so the test gap is not forgotten when the helper is eventually extracted.
