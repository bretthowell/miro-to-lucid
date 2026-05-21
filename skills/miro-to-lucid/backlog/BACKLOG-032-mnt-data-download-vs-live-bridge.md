---
id: BACKLOG-032
title: Disambiguate download-style mounts (e.g., OpenAI /mnt/data) from live bridges in the staging probe
category: edge-case
status: open
discovered_at_utc: 2026-05-21T00:00:00Z
discovered_by: Cross-vendor compatibility review (skill-compatibility-2026-05-20.md) + Plan subagent analysis
location:
  - skills/miro-to-lucid/SKILL.md (## Starting The Server, Coach mode Option A)
  - skills/miro-to-lucid/references/skill-conformance.md (Coach-mode source staging)
github_issue: null
applies_to_versions: ">=1.1.0"
---

## Problem

The current bridge-probe in SKILL.md tests mkdir + write + overwrite + delete on a nested path. This catches `bindfs`-style restricted-write mounts (Anthropic Claude Cowork: creates/writes/overwrites work, `rm` fails) and steers them into the staging path with the right operational quirks. It does not, however, distinguish between two superficially-similar cases:

1. **Live bridge**: writes appear in the user's filesystem live, as the user navigates their normal file manager. Cowork's outputs is this — bindfs-restricted, but live.
2. **Download artifact path**: writes are buffered into a sandbox-only filesystem and exposed to the user only via an explicit "download" action in the harness UI. OpenAI hosted shell's `/mnt/data` is this — the user sees the file *after* they click download, not in their filesystem live.

The probe succeeds in both cases (creates and writes work). But for a download path, the user can't `python3 <path>/run.py` afterward — the file isn't on their filesystem yet, and even after download it's typically placed in `~/Downloads/`, not at the path the agent named.

## Proposed change

Add a second probe step: after writing the marker file, the agent asks the user explicitly: *"Does a file named `bridge-test.txt` appear in a folder you can browse on your Mac right now, without you clicking 'download' anywhere in this chat?"* The yes/no answer disambiguates live bridge from download artifact. If "download required," treat it as Option B (user-side discovery), not Option A.

This is a small SKILL.md prose addition. No code change.

## Notes

Defer until a hosted-sandbox harness other than Cowork actually invokes this skill. Cowork's case is now correctly handled (live bridge with bindfs restrictions). Until OpenAI hosted shell, ChatGPT agent, or a similar harness is observed running the skill, the probe's behavior is academic.

Pairs with BACKLOG-031 (decouple runtime state from `project_root`): if runtime state moved to a user-writable directory outside the staged source, the download-vs-live distinction matters less for runtime, but still matters for invocation path discovery.
