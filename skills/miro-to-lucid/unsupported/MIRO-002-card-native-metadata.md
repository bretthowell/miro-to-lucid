---
id: MIRO-002
title: Native Miro card metadata
provider: miro
status: not-planned
reason: out-of-scope
discovered_at_utc: 2026-05-20T00:00:00Z
github_issue: null
---

## What is not translated

Native card behavior and full card metadata are not recreated as Lucid-native
card objects.

## Why it is not implemented

Cards are intentionally approximated as rectangles. The translator preserves the
title and limited metadata such as assignee ID in custom data.

## Workaround for users

Review imported cards and recreate task metadata in the destination workflow
tool if it is operationally important.

## What would change this

A destination primitive for the required card semantics, plus fixture-backed
Miro card payload coverage.
