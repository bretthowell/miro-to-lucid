---
id: BACKLOG-033
title: Document OAuth callback failure mode for hosted-harness port forwarding / preview tunnels
category: edge-case
status: open
discovered_at_utc: 2026-05-21T00:00:00Z
discovered_by: Cross-vendor compatibility review + Plan subagent unknown-unknowns
location:
  - skills/miro-to-lucid/SKILL.md (## Starting The Server, Coach mode)
github_issue: null
applies_to_versions: ">=1.1.0"
---

## Problem

Some hosted-sandbox harnesses (Anthropic Claude Code Cloud, possibly future Cowork modes, OpenAI hosted shell with `--no-localhost`-style flags) may offer a port-forward or preview tunnel that makes a sandbox-bound localhost service reachable from the user's browser via a public URL. The skill currently treats coach-mode localhost as unreachable, full stop, and routes the user to run the server on their own Mac instead.

If a future harness *does* expose such a tunnel and the user enables it, the migration tool's OAuth callbacks (configured in the user's Miro and Lucid developer apps as `http://localhost:8765/auth/<provider>/callback`) **still won't work**: providers will redirect to the literal `localhost` URL, which the user's browser will try to resolve to its own loopback (the user's Mac), not the harness's tunnel. The user can't reconfigure callbacks to the tunnel URL on a per-session basis without reconfiguring their dev apps, which is friction they shouldn't need to do for a session that's about to be torn down.

## Proposed change

Add a paragraph to SKILL.md `## Starting The Server` coach mode (probably in Option A intro, since that's where the topology question lives):

> If your harness exposes a port-forward or preview tunnel that would make a sandbox-bound `localhost:8765` reachable from the user's browser via a public URL, **do not encourage the user to start the server in the sandbox via that tunnel**. The migration tool's OAuth callbacks point at `http://localhost:8765/auth/<provider>/callback` — providers redirect to that literal URL on success, and the user's browser will try to resolve `localhost` to their own machine, not the tunnel's public URL. The OAuth flow will fail with a connection-refused error. This is a deliberate trade-off: the tool is designed for user-machine localhost, where the OAuth roundtrip works without per-session callback-URL configuration. Use Option A (real bridge staging) or Option B (user-side discovery) — both put the server on the user's Mac, where the callback URLs already match.

This is a one-paragraph addition. No code change.

## Notes

Defer until a harness with such a tunnel actually invokes this skill and a user attempts the OAuth flow through it. Today, no surveyed harness pushes users toward this pattern, so the failure is theoretical. Pre-documenting it prevents a future support ticket but also adds prose to SKILL.md that may not pay rent.

A more thorough fix would let the user override the OAuth callback URL via env var (so the tunnel public URL becomes the callback), but that requires reconfiguring the Miro and Lucid developer apps per-session — friction the tool's "local server" design exists to avoid. Not worth pursuing unless tunnel-based workflows become common.
