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
- Timestamped skill zip packaging via `make package-skill`.
- GitHub contribution templates, issue templates, CI workflow, and release workflow.

### Security

- Added localhost bind/Host checks, write-token protection for mutating web API routes, OAuth state validation, masked credential state, and gitignore rules for local secrets and generated artifacts.

### Resolved From Backlog

- None in this release.

### Notes

- Release artifacts are generated, not committed. Use GitHub Releases for downloadable zips.
