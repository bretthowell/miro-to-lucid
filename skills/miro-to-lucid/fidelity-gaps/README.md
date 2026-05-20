---
title: Miro-to-Lucid Fidelity Gaps
maintained_in_skill: true
last_updated_utc: 2026-05-20T00:00:00Z
---

# Fidelity Gaps

One file per visual or content parity gap. Append, never consolidate. This directory helps users, contributors, and agents distinguish known translation loss from new defects.

Use the same taxonomy as the GitHub fidelity issue template: `content`, `color`, `shape`, `size`, `position`, `connector`, `grouping`, `unsupported-fallback`, and `payload-chunking`.

## Open

- [FID-001](FID-001-text-block-style-dropped.md) - `translator/shape_mapper.py:315-316` - Lucid text blocks intentionally drop style fields
- [FID-002](FID-002-rotated-frame-container-fallback.md) - `translator/shape_mapper.py:317-319` - rotated frames become rectangles instead of containers
- [FID-003](FID-003-transparent-colors-white.md) - `translator/style_mapper.py:34-35` - transparent colors normalize to white
- [FID-004](FID-004-image-url-durability.md) - `translator/shape_mapper.py:145-157` - URL-only images may not remain durable after import
- [FID-005](FID-005-connector-endpoint-defaulting.md) - `translator/core.py:131-135` - connectors without endpoint positions leave terminal placement to Lucid
- [FID-006](FID-006-rich-text-renderer-normalization.md) - `docs/development/phase-001-retrospective.md:102` - rich text may normalize fonts, padding, wrapping, and HTML details
- [FID-007](FID-007-group-layer-rendering-unknown.md) - `docs/APIs/lucid-standard-import-reference.md:171-174` - group/layer JSON validates locally but exact editor behavior requires Lucid rendering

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
