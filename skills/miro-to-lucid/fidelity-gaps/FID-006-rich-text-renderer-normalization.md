---
id: FID-006
title: Rich text may normalize in Lucid rendering
category: fidelity-gap
class: content
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
github_issue: null
miro_input_example: "Miro item with rich HTML content or typography"
lucid_output_example: "Lucid text content accepted by Standard Import"
---

## Symptom

Fonts, padding, wrapping, and some HTML details can differ from Miro even when
text content is present.

## Root cause (current understanding)

The phase retrospective records rich text and typography as partially supported,
with final rendering subject to Lucid normalization.

## Workaround

Use the fidelity report to locate approximations, then review important text in
Lucid before treating the migration as final.

## Path forward (if pursued)

Add focused fixtures and live-render checks for the highest-value typography
cases before expanding emitted text style fields.
