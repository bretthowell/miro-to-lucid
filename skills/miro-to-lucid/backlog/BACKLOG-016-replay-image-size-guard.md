---
id: BACKLOG-016
title: Replay loader reads every images/* file into memory without size limits
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 (x-high) read-only review
location:
  - miro/replay.py:90-95
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

`load_replay_board` iterates `<replay_dir>/images/` and calls `.read_bytes()` on each file with no size or count cap. A replay snapshot from an untrusted source — or a corrupted snapshot — containing a multi-GB file under `images/` will OOM the process before extraction even begins.

## Proposed change

Add a per-asset size guard (suggested default 50 MB) and a per-snapshot file count cap (suggested default 5000). On exceed, skip the asset and append a clear warning to the returned `MiroBoardModel.warnings` rather than failing the whole load.

## Notes

Snapshot directories are user-controlled by definition (this is the local replay path), so the guard is about resilience and clear failure modes rather than security. Document the new limits in `references/operations.md` or `docs/workflow.md`.
