---
id: MIRO-004
title: Widget stack internals
provider: miro
status: not-planned
reason: api-not-exposed
discovered_at_utc: 2026-05-20T00:00:00Z
github_issue: null
---

## What is not translated

The internal contents and behavior of Miro widget stacks are not expanded into
individual Lucid objects.

## Why it is not implemented

The current translator note says widget stack internals were not exposed by the
replay payload.

## Workaround for users

Export or recreate the underlying widget content manually before migration if
the stack contents matter.

## What would change this

Miro payloads that expose stack internals in a stable, fixture-testable shape.
