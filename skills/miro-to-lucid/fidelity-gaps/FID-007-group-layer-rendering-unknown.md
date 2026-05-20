---
id: FID-007
title: Group and layer editor behavior needs Lucid review
category: fidelity-gap
class: grouping
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
github_issue: null
miro_input_example: "Parented Miro items"
lucid_output_example: "Lucid groups and Imported Miro content layer"
---

## Symptom

Parent-child relationships can validate locally, but exact grouping and layer
behavior in the Lucid editor may not match Miro.

## Root cause (current understanding)

The local reference notes groups and layers are schema-validated locally, while
exact editor behavior still requires Lucid rendering.

## Workaround

Inspect grouped sections in Lucid after upload, especially nested or framed
content.

## Path forward (if pursued)

Add live acceptance notes or screenshot-based checks for representative grouped
fixtures.
