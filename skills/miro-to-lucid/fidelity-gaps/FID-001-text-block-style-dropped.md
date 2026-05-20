---
id: FID-001
title: Text block style fields are dropped
category: fidelity-gap
class: content
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
github_issue: null
miro_input_example: "Miro text item with fontFamily, fontSize, align, or color style"
lucid_output_example: "Lucid shape type text with empty style object"
---

## Symptom

Standalone Miro text can import without its source text styling.

## Root cause (current understanding)

`translator/shape_mapper.py` clears style for Lucid `type: "text"` because the
local Lucid reference says text blocks do not accept style fields.

## Workaround

After import, adjust standalone text formatting in Lucid.

## Path forward (if pursued)

Only restore specific text fields after a Lucid Standard Import source or live
acceptance test proves they are accepted for text blocks.
