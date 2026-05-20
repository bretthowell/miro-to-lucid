---
title: Miro-to-Lucid Engineering Backlog
maintained_in_skill: true
last_updated_utc: 2026-05-20T00:00:00Z
---

# Engineering Backlog

One file per finding. Append, never consolidate. Agents and reviewers: read individual files for full context; this index is a directory only.

Use this directory for engineering defects, edge cases, refactors, and code-quality findings that are not yet GitHub Issues or that need to travel with the skill for offline agent use.

## Open - trivial fixes

No entries yet.

## Open - substantial / edge cases

No entries yet.

## Tracked in GitHub

No entries yet.

## Resolved this release

No entries yet. Resolved entries move to `resolved/` at release boundaries.

## Entry Format

Create `BACKLOG-NNN-short-slug.md` with frontmatter and a compact body:

```markdown
---
id: BACKLOG-NNN
title: Short finding title
category: trivial-fix
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: reviewer or agent name
location:
  - path/to/file.py:10-20
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

What is wrong or risky?

## Proposed change

What should change?

## Notes

Any constraints, tests, or deferral rationale.
```

Keep entry files near 80 lines. Do not include secrets, private run data, logs, or customer content.
