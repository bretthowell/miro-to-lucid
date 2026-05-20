---
title: Miro-to-Lucid Fidelity Gaps
maintained_in_skill: true
last_updated_utc: 2026-05-20T00:00:00Z
---

# Fidelity Gaps

One file per visual or content parity gap. Append, never consolidate. This directory helps users, contributors, and agents distinguish known translation loss from new defects.

Use the same taxonomy as the GitHub fidelity issue template: `content`, `color`, `shape`, `size`, `position`, `connector`, `grouping`, `unsupported-fallback`, and `payload-chunking`.

## Open

No entries yet.

## Tracked in GitHub

No entries yet.

## Resolved this release

No entries yet. Resolved entries move to `resolved/` at release boundaries.

## Entry Format

Create `FID-NNN-short-slug.md` with frontmatter and a compact body:

```markdown
---
id: FID-NNN
title: Short visual gap title
category: fidelity-gap
class: position
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: reviewer or agent name
github_issue: null
miro_input_example: sanitized fixture or null
lucid_output_example: sanitized fixture or null
---

## Symptom

What looks or reads differently?

## Root cause (current understanding)

What mapping, API, or renderer limitation appears responsible?

## Workaround

What can users do today?

## Path forward (if pursued)

What implementation path should be tested?
```

Keep entry files near 80 lines. Use sanitized fixtures or descriptions only.
