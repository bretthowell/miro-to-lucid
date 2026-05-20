---
title: Miro-to-Lucid Unsupported Features
maintained_in_skill: true
last_updated_utc: 2026-05-20T00:00:00Z
---

# Unsupported Features

One file per intentionally unsupported feature or provider capability. This is a design-decision register, not a defect list.

Use this directory when something is not translated because the provider API does not expose enough data, Lucid Standard Import lacks a target primitive, the behavior is out of scope, or the workaround is safer than an approximation.

## Miro Features

- [MIRO-001](MIRO-001-kanban-native-behavior.md) - `translator/shape_mapper.py:169-180` - native kanban lanes and behavior are approximated
- [MIRO-002](MIRO-002-card-native-metadata.md) - `translator/shape_mapper.py:119-130` - cards become rectangles with limited custom data
- [MIRO-003](MIRO-003-doc-native-behavior.md) - `translator/shape_mapper.py:182-193` - docs flatten into rectangle text
- [MIRO-004](MIRO-004-widget-stack-internals.md) - `translator/shape_mapper.py:206-215` - widget stack internals are not exposed by replay payloads
- [MIRO-005](MIRO-005-people-widget-avatars.md) - `translator/shape_mapper.py:239-248` - people widget names and avatars are not translated
- [MIRO-006](MIRO-006-spinner-interactivity.md) - `translator/shape_mapper.py:217-226` - spinner behavior is represented as a static circle
- [MIRO-007](MIRO-007-alignment-scale-behavior.md) - `translator/shape_mapper.py:228-237` - alignment scale behavior is represented as a static rectangle

## Lucid Features

No entries yet.

## Reconsider If Provider Support Changes

No entries yet.

## Entry Format

Create `MIRO-NNN-short-slug.md` or `LUCID-NNN-short-slug.md` with frontmatter and a compact body:

```markdown
---
id: MIRO-NNN
title: Short unsupported feature title
provider: miro
status: not-planned
reason: api-not-exposed
discovered_at_utc: 2026-05-20T00:00:00Z
github_issue: null
---

## What is not translated

What feature, metadata, or behavior is not supported?

## Why it is not implemented

What is the technical or scope rationale?

## Workaround for users

What can users do today?

## What would change this

What upstream API, importer, or project decision would make support realistic?
```

Keep entry files near 80 lines. Do not treat deliberate non-coverage as a bug unless the rationale is wrong or outdated.
