---
id: BACKLOG-034
title: Auto-file bug-report path may misattribute issues if sandbox `gh` is authenticated as a service account
category: edge-case
status: open
discovered_at_utc: 2026-05-21T00:00:00Z
discovered_by: Cross-vendor compatibility review + Plan subagent unknown-unknowns
location:
  - skills/miro-to-lucid/SKILL.md (## Bug Reporting And Escalation, Auto-file path option 1)
github_issue: null
applies_to_versions: ">=1.1.0"
---

## Problem

The `## Bug Reporting And Escalation` section currently instructs the agent to check `gh auth status` and, if authenticated, run `gh issue create --repo bretthowell/miro-to-lucid --title ... --body-file ... --label bug` on the user's behalf. The check assumes the authenticated identity is the user's own GitHub account.

In coach-mode-with-bridge sandboxes, that assumption can be wrong: some sandboxed agent harnesses preauthenticate a `gh` binary as a service identity (the harness's own GitHub app, a shared bot account, or an internal automation user). `gh auth status` returns 0 in that case, the agent proceeds with `gh issue create`, and the issue is filed under the wrong identity — misattributed in the public issue tracker.

## Proposed change

Add a defensive check before auto-filing. The agent runs `gh auth status` and inspects the authenticated username. If the username matches a known service-account pattern (contains `bot`, `agent`, `automation`, or doesn't match a name the user has used in this conversation), fall through to option 2 (walk the user through filing in their own browser) rather than auto-filing.

Concrete language to add to the auto-file path:

> Before running `gh issue create`, run `gh auth status` and inspect the authenticated username. If the username is clearly a service/bot identity (contains `bot`, `agent`, `automation`, or doesn't match a name the user has used in this conversation), do not auto-file — fall through to option 2 with a brief explanation: *"I can't file this on your behalf from here because my sandbox is authenticated as a service account, not your GitHub identity. Here's the issue body — please paste it into the GitHub UI yourself."*

The check isn't bulletproof (a service account named `brett-helper-bot` would slip through if "bot" isn't in the deny-list), but it covers the obvious cases.

## Notes

Defer until a real misattributed issue actually surfaces in the public tracker. The likelihood is low today (most hosted harnesses don't ship pre-authenticated `gh` binaries), and the fix is small enough to apply quickly if it becomes a problem. The downside of pre-emptive defense is added prose in SKILL.md.

Related: in coach mode without a write bridge, `gh` likely isn't on PATH at all (the agent's sandbox doesn't have it), so the question is moot. The misattribution risk is specifically in bridge-equipped sandbox harnesses that ship `gh` preinstalled.
