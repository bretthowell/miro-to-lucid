---
id: BACKLOG-028
title: Upstream skill-creator does not document user-runs-bundled-script pattern
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Claude Opus 4.7 + Plan subagent design pass (1.1.0 RC2 fix)
location:
  - skills/miro-to-lucid/SKILL.md
  - skills/miro-to-lucid/run.py
  - skills/miro-to-lucid/references/skill-conformance.md
github_issue: null
applies_to_versions: ">=1.1.0"
---

## Problem

Anthropic's `skill-creator` plugin (the de facto reference for agent-skill packaging conventions) does not document the case where a skill's bundled scripts must be invoked by the **user** on the **user's own machine**, while the agent is running in a hosted sandbox without direct shell access to that machine. skill-creator's own scripts (`package_skill.py`, `run_loop.py`, `aggregate_benchmark.py`) are invoked by the agent in the agent's shell, with the agent's `cwd` at the skill directory. That model doesn't transfer to skills like this one, where the bundled tool is a local web server and OAuth callbacks need to reach the user's actual `localhost`.

Without an upstream pattern, every skill of this shape has to invent its own. miro-to-lucid invented `run.py` at the skill root plus a three-mode SKILL.md runbook (drive / coach with write bridge / coach without bridge). That works, but other skill authors are likely to hit the same gap and reinvent it imperfectly. The bug that motivated this entry — the agent telling the user to run commands against a hardcoded `~/.claude/skills/...` path that didn't exist on their Mac because Cowork installs skills under a different deep path — is the kind of failure mode the upstream convention should head off.

## Proposed change

Not a code change in this project. File feedback upstream against skill-creator (or the relevant Anthropic skill-format documentation) asking for:

1. A documented pattern for **user-invoked bundled scripts** — where the user runs the script directly, not the agent. Topics worth covering: how the user discovers the install path; how the agent in a sandbox helps without false enumeration of harness-specific paths; the staging-from-sandbox pattern when a write bridge is available; the `Path(__file__).resolve()` self-location primitive as the canonical answer to "where am I."
2. An environment-variable convention (e.g., `$AGENT_SKILL_PATH` or `$SKILL_HOME`) that the harness sets when invoking a skill, exposing the skill's install root to bash. If/when this lands, the project's discovery snippet and `run.py` invocation simplify dramatically and the staging fallback becomes optional.
3. A documented pattern for **staging skill resources to the user's filesystem from a hosted sandbox**, including consent flow, version reconciliation, and the "do not clobber locally modified copies" rule.

## Notes

This is an upstream/community feedback item, not a code change in this repo. Track it here so future maintainers know why `run.py` and the discovery snippet exist in their current shape, and so the pattern can be retired or simplified if the upstream gap closes. The current implementation is correct for today's spec; it should be re-examined whenever skill-creator updates its conventions.
