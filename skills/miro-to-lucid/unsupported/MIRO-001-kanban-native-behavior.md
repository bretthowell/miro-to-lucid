---
id: MIRO-001
title: Native kanban lanes and behavior
provider: miro
status: not-planned
reason: importer-lacks-primitive
discovered_at_utc: 2026-05-20T00:00:00Z
github_issue: null
---

## What is not translated

Miro kanban lane behavior, native card interactions, and board-specific kanban
semantics are not recreated as a Lucid kanban object.

## Why it is not implemented

The translator emits a `rectangleContainer` and notes that Miro kanban
lanes/native behavior were approximated.

## Workaround for users

Use the imported container and cards as a visual starting point, then rebuild
native workflow behavior in Lucid if needed.

## What would change this

A reliable Miro kanban payload schema plus a Lucid Standard Import primitive
that can express native kanban behavior.
