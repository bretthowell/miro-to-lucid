---
id: MIRO-007
title: Alignment scale behavior
provider: miro
status: not-planned
reason: importer-lacks-primitive
discovered_at_utc: 2026-05-20T00:00:00Z
github_issue: null
---

## What is not translated

The interactive behavior and semantics of Miro alignment scale widgets are not
translated.

## Why it is not implemented

Alignment scales are approximated as static rectangles with custom data.

## Workaround for users

Use the imported rectangle as a location marker and rebuild any scale or voting
workflow manually.

## What would change this

A supported Lucid primitive for the scale behavior or a project decision to
model the scale as multiple editable Lucid shapes.
