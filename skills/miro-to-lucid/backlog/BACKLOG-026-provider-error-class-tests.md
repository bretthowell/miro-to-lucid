---
id: BACKLOG-026
title: Add systematic provider error class tests
category: edge-case
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
location:
  - docs/development/phase-004-future-roadmap.md:72
  - miro/client.py
  - lucid/client.py
github_issue: null
applies_to_versions: ">=1.0.0"
---

## Problem

The roadmap calls out rate limit, expired token, insufficient scope, not found,
transient failure, malformed response, and payload rejection cases. Existing
client tests cover some HTTP failures, but not the full provider error matrix.

## Proposed change

Add table-driven tests for Miro and Lucid client responses and assert the
resulting exception class, message shape, and retry behavior where applicable.

## Notes

Use fake sessions. Do not make live provider calls from these tests.
