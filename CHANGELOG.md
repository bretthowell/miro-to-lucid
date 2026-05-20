# Changelog

All notable changes to this project are documented here.

## [1.0.0] - 2026-05-20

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
