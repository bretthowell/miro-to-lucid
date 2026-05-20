---
id: MIRO-006
title: Spinner widget interactivity
provider: miro
status: not-planned
reason: out-of-scope
discovered_at_utc: 2026-05-20T00:00:00Z
github_issue: null
---

## What is not translated

Spinner widget interaction, state, and behavior are not recreated.

## Why it is not implemented

The translator emits a static Lucid circle and records that Miro spinner
behavior was approximated.

## Workaround for users

Use the imported circle as a marker, then recreate the intended interaction in a
destination-specific way if needed.

## What would change this

A concrete Lucid target behavior and tests showing how Miro spinner state maps
to it.
