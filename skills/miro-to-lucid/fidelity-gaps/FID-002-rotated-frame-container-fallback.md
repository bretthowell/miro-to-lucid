---
id: FID-002
title: Rotated frames lose container semantics
category: fidelity-gap
class: grouping
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
github_issue: null
miro_input_example: "Miro frame with non-zero geometry.rotation"
lucid_output_example: "Lucid rectangle with rotation instead of rectangleContainer"
---

## Symptom

A rotated Miro frame is preserved visually as a rectangle, but does not behave
as a Lucid container.

## Root cause (current understanding)

The translator falls back from `rectangleContainer` to `rectangle` when a
container would also need rotation.

## Workaround

Recreate the rotated frame as a Lucid container manually if container behavior
matters more than rotation.

## Path forward (if pursued)

Test whether Lucid now supports rotated containers or model the visual frame and
grouping behavior separately.
