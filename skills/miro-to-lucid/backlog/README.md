---
title: Miro-to-Lucid Engineering Backlog
maintained_in_skill: true
last_updated_utc: 2026-05-20T00:00:00Z
---

# Engineering Backlog

One file per finding. Append, never consolidate. Agents and reviewers: read individual files for full context; this index is a directory only.

Use this directory for engineering defects, edge cases, refactors, and code-quality findings that are not yet GitHub Issues or that need to travel with the skill for offline agent use.

## Open - trivial fixes

- [BACKLOG-001](BACKLOG-001-state-secrets-shadow.md) - `web/state.py:134` - local `secrets` shadows stdlib module
- [BACKLOG-002](BACKLOG-002-translator-dead-id-allocation.md) - `translator/core.py:308,369` - LucidLine id allocated then overwritten one line later
- [BACKLOG-003](BACKLOG-003-packager-empty-image-names.md) - `lucid/packager.py:33-37` - dot/dotdot/empty image filenames not rejected
- [BACKLOG-004](BACKLOG-004-config-env-parse-errors.md) - `config.py:50-61` - malformed env values raise raw ValueError out of load_config
- [BACKLOG-005](BACKLOG-005-oauth-bind-error-leak.md) - `auth/local_server.py:115` - port conflict surfaces as raw OSError stack
- [BACKLOG-006](BACKLOG-006-content-length-parse.md) - `web/server.py:664` - non-numeric Content-Length yields 500 instead of 400
- [BACKLOG-007](BACKLOG-007-image-redirect-rewrite.md) - `miro/extractor.py:50` - image URL redirect rewrite is a literal substring swap
- [BACKLOG-008](BACKLOG-008-oauth-session-id-counter.md) - `web/server.py:152` - session_id uses len() as counter (collision after pruning)
- [BACKLOG-009](BACKLOG-009-report-regex-coupling.md) - `web/run_index.py:75-78` - run-summary parser regexes against text report
- [BACKLOG-010](BACKLOG-010-web-server-unused-imports.md) - `web/server.py:18` - unused typing imports `Callable`, `Dict`

## Open - substantial / edge cases

- [BACKLOG-011](BACKLOG-011-job-state-unbounded-growth.md) - `web/jobs.py`, `web/server.py:116` - JobManager and OAuth sessions grow without bound
- [BACKLOG-012](BACKLOG-012-job-traceback-in-response.md) - `web/jobs.py:138-144` - full Python traceback embedded in job error JSON
- [BACKLOG-013](BACKLOG-013-absolute-center-cycle-detection.md) - `translator/core.py:205-227` - parent-chain recursion has no cycle detection
- [BACKLOG-014](BACKLOG-014-kanban-layout-zero-sentinel.md) - `translator/core.py:258` - kanban card layout uses (0,0) as "unset" sentinel
- [BACKLOG-015](BACKLOG-015-extractor-mutates-items.md) - `miro/extractor.py:62-67` - image caching mutates MiroItem.raw in place
- [BACKLOG-016](BACKLOG-016-replay-image-size-guard.md) - `miro/replay.py:90-95` - replay loader reads all images/* with no size cap
- [BACKLOG-017](BACKLOG-017-host-check-non-get-post.md) - `web/server.py` - Host header validation only runs on GET/POST
- [BACKLOG-018](BACKLOG-018-run-id-validation-symmetry.md) - `web/server.py`, `web/run_index.py:296` - run-ID validated at different layers for GET vs POST
- [BACKLOG-019](BACKLOG-019-config-update-payload-validation.md) - `web/state.py:save_config_update` - malformed payloads silently accepted
- [BACKLOG-020](BACKLOG-020-list-boards-blocking.md) - `web/server.py:list_boards` - synchronous Miro pagination blocks the GET handler
- [BACKLOG-021](BACKLOG-021-board-select-out-of-range.md) - `main.py:207-215` - CLI out-of-range numeric input is treated as a literal board ID
- [BACKLOG-022](BACKLOG-022-oauth-port-silent-override.md) - `web/server.py` - user-saved OAuth redirect port is silently overridden
- [BACKLOG-023](BACKLOG-023-visual-fixture-coverage.md) - `docs/development/phase-004-future-roadmap.md:21` - visual fixture boards do not yet cover each major mapping class
- [BACKLOG-024](BACKLOG-024-mapper-specific-regressions.md) - `docs/development/phase-004-future-roadmap.md:22` - mapper-specific fidelity regressions need focused tests
- [BACKLOG-025](BACKLOG-025-report-snapshot-regressions.md) - `docs/development/phase-004-future-roadmap.md:24` - fidelity reports are not snapshot-tested per fixture
- [BACKLOG-026](BACKLOG-026-provider-error-class-tests.md) - `docs/development/phase-004-future-roadmap.md:72` - provider error classes need systematic tests
- [BACKLOG-027](BACKLOG-027-granular-job-progress.md) - `docs/development/design-inputs/phase-003-designer-handoff.md:12-13` - long-running jobs expose coarse progress lines only
- [BACKLOG-028](BACKLOG-028-skill-creator-bootstrap-gap.md) - `SKILL.md` / `run.py` - upstream skill-creator does not document the user-runs-bundled-script pattern; raise as community feedback
- [BACKLOG-029](BACKLOG-029-staging-test-fixtures.md) - `SKILL.md` / `tests/` - coach-mode staging path is prose-only; extract to a helper script and add fixtures when the contract stabilizes
- [BACKLOG-030](BACKLOG-030-server-already-running-ux.md) - `scripts/start_server.py:60-65` - "Server already responding" message is ambiguous for non-developers; clearer messaging + optional `--restart` flag (no auto port-shift)
- [BACKLOG-031](BACKLOG-031-decouple-runtime-state-from-project-root.md) - `scripts/start_server.py`, `config.py`, `web/server.py` - runtime state (log, PID, .env, .migration-runs/) all live inside project_root; staged read-only sources break writes. RC4 hotfixed via chmod + defensive log-open; structural fix is to decouple `--state-dir` from `--project-root`
- [BACKLOG-032](BACKLOG-032-mnt-data-download-vs-live-bridge.md) - `SKILL.md` coach-mode Option A - bridge probe doesn't distinguish live mounts (Cowork outputs) from download-artifact paths (OpenAI `/mnt/data`); add a user-confirmation step before staging on a non-Cowork hosted harness
- [BACKLOG-033](BACKLOG-033-harness-tunnel-oauth.md) - `SKILL.md` coach mode - if a harness exposes a port-forward/preview tunnel that routes sandbox `localhost:8765` to the user's browser, OAuth callbacks still won't work because providers redirect to literal `localhost`; document the failure mode preemptively
- [BACKLOG-034](BACKLOG-034-gh-service-account-misattribution.md) - `SKILL.md` `## Bug Reporting And Escalation` - auto-file path may file issues under a sandbox-preauthenticated service identity if `gh auth status` returns 0 for a non-user account; add a username sanity check before `gh issue create`
- [BACKLOG-035](BACKLOG-035-agent-assisted-env-setup.md) - `SKILL.md` / `.env` setup - optional agent-assisted OAuth app credential writing would improve ergonomics but changes credential-transit risk; requires explicit consent and SECURITY.md refresh
- [BACKLOG-036](BACKLOG-036-run-py-stop-status.md) - `run.py` / `scripts/stop_server.py` / `scripts/server_status.py` - add `run.py --stop` and `run.py --status` so users keep one remembered path for start, stop, and status

## Tracked in GitHub

No entries yet.

## Resolved this release

No entries yet. Resolved entries move to `resolved/` at release boundaries.

## Entry Format

Create `BACKLOG-NNN-short-slug.md` with frontmatter and a compact body:

```markdown
---
id: BACKLOG-NNN
title: Short finding title
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: reviewer or agent name
location:
  - path/to/file.py:10-20
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

What is wrong or risky?

## Proposed change

What should change?

## Notes

Any constraints, tests, or deferral rationale.
```

Keep entry files near 80 lines. Do not include secrets, private run data, logs, or customer content.
