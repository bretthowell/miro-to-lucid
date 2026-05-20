---
id: FID-003
title: Transparent colors normalize to white
category: fidelity-gap
class: color
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
github_issue: null
miro_input_example: "Miro style fillColor or strokeColor set to transparent"
lucid_output_example: "Lucid color field set to #FFFFFF"
---

## Symptom

Transparent fills or strokes can become visible white areas in Lucid.

## Root cause (current understanding)

`translator/style_mapper.py` maps the literal color token `transparent` to
`#FFFFFF` to keep Lucid color fields valid.

## Workaround

Remove or restyle the affected fill/stroke after import.

## Path forward (if pursued)

Verify a Lucid-supported transparency or opacity representation and add it to
the validator before changing output.
