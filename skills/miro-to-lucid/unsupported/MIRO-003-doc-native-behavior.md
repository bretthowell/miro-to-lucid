---
id: MIRO-003
title: Native Miro doc behavior
provider: miro
status: not-planned
reason: importer-lacks-primitive
discovered_at_utc: 2026-05-20T00:00:00Z
github_issue: null
---

## What is not translated

Miro doc behavior, editing model, and structured document semantics are not
translated.

## Why it is not implemented

`doc_format` items are flattened into a Lucid rectangle with text and a note
that Miro doc behavior was flattened.

## Workaround for users

Treat the imported shape as a visual reference and move important content into a
native document surface manually.

## What would change this

A documented Lucid import target for doc-like behavior and representative Miro
doc fixtures.
