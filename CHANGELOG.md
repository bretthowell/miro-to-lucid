# Changelog

All notable changes to this project are documented here.

## [1.0.1] - Unreleased

### Changed

- Bumped source metadata to `1.0.1-2026-05-20T20:57:46Z` for post-release README presentation work.
- Added prominent README header treatment with the same inline Miro and Lucid marks used by the local web UI header and welcome modal.
- Added a smaller Buy Me a Coffee maintenance-support button below the README fast-start prompt.
- Added top-of-README agent prompts so users can ask Claude Co-Work, Gemini, Codex, or another trusted agent to find the latest downloadable `.skill` artifact from the release page, surface concerns plainly, provide install instructions, and then invoke the installed skill.
- Added an end-of-README YAML metadata block for current source and published release facts.

### Notes

- No GitHub Release has been published for `1.0.1`; the current downloadable release remains [`v1.0.0`](https://github.com/bretthowell/miro-to-lucid/releases/tag/v1.0.0).

## [1.0.0] - 2026-05-20

### Published Release

- Published source repository: <https://github.com/bretthowell/miro-to-lucid>
- Published GitHub Release: <https://github.com/bretthowell/miro-to-lucid/releases/tag/v1.0.0>
- Published tag: `v1.0.0`
- Tagged commit: `e71ec5ecb1d876bd2179658511ff774a546a5b7f`
- Published distribution version: `1.0.0-2026-05-20T20-55-00Z`
- Published assets:
  - `miro-to-lucid-1.0.0-2026-05-20T20-55-00Z.zip`
  - `miro-to-lucid-1.0.0-2026-05-20T20-55-00Z.skill`
  - `miro-to-lucid-1.0.0-2026-05-20T20-55-00Z.SHA256SUMS`
  - `miro-to-lucid-1.0.0-2026-05-20T20-55-00Z.SHA256SUMS.sig`
  - `signing-public.pem`
- Release-signing public key fingerprint: `8d0046f1d1caa34c5d61a24ae3b8959ef098b8f4bc668b22a0d67a62ef95ac1c`
- Release verification before upload:
  - `.zip` and `.skill` were byte-identical.
  - `shasum -a 256 -c` verified both archives against `SHA256SUMS`.
  - `openssl dgst -sha256 -verify` verified the detached signature over `SHA256SUMS`.

### Added

- Local Miro-to-Lucid migration CLI with OAuth, extraction, translation, Lucid packaging, and optional upload.
- Localhost-only web console with DAG workflow, setup guidance, OAuth helpers, run history, replay, generation, upload, verification, and report access.
- Persistent local run archives for replay and fidelity iteration.
- Local-first TDD harness with mocked provider behavior.
- Claude Skill distribution under `skills/miro-to-lucid`.
- MIT license, provider/use notices, and security disposition.
- Timestamped skill zip packaging via `make package-skill`, now producing both a canonical `.zip` and a byte-identical `.skill` alias so Claude Desktop / Claude Code installers can consume the artifact directly without renaming.
- `SHA256SUMS` release manifest generation and optional detached maintainer signatures for release integrity verification.
- GitHub contribution templates, issue templates, CI workflow, and release workflow.
- README Quick Start section, `docs/install.md` walkthrough for Claude Desktop / Claude Code / direct Python paths, and an agent-operated opt-in update-check protocol documented in `SKILL.md` and `docs/install.md`.
- `skills/miro-to-lucid/references/skill-conformance.md` and `skills/miro-to-lucid/references/security-invariants.md` recording the load-bearing skill-shape and security-posture choices in the source so future maintainers do not rewind them without re-review.

### Security

- Added localhost bind/Host checks, write-token protection for mutating web API routes, OAuth state validation, masked credential state, and gitignore rules for local secrets and generated artifacts.

### Resolved From Backlog

- None in this release.

### Notes

- Release artifacts are generated, not committed. Use GitHub Releases for downloadable zips.
