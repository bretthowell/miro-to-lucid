---
id: FID-005
title: Missing connector endpoint positions default in Lucid
category: fidelity-gap
class: connector
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
github_issue: null
miro_input_example: "Connector endpoint without position or snapTo data"
lucid_output_example: "shapeEndpoint without position"
---

## Symptom

Connector terminals can attach to a different side or point than they did in
Miro.

## Root cause (current understanding)

The translator only emits endpoint `position` when Miro provides relative
endpoint data. Otherwise Lucid chooses the default terminal placement.

## Workaround

Review connectors after import and manually adjust endpoints where attachment
side matters.

## Path forward (if pursued)

Infer endpoint positions from connector geometry when Miro omits explicit
relative endpoint data.
