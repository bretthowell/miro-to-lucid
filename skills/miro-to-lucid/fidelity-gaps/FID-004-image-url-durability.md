---
id: FID-004
title: URL-only images may not stay durable
category: fidelity-gap
class: content
status: open
discovered_at_utc: 2026-05-20T00:00:00Z
discovered_by: Codex
github_issue: null
miro_input_example: "Image item with imageUrl but no cached imageRef"
lucid_output_example: "Lucid image object with external url"
---

## Symptom

An image can render initially from a URL but later fail if the URL is private,
expires, or requires Miro authorization.

## Root cause (current understanding)

When cached bytes are unavailable, the translator emits an external image URL
and records a note that private Miro URLs may require future asset caching.

## Workaround

Run acquisition with image caching available, or replace the affected image in
Lucid after import.

## Path forward (if pursued)

Improve extraction coverage for image bytes and make reports separate embedded
images from URL-only image references.
