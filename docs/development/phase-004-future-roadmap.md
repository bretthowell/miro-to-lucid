# Phase 004 Roadmap: Future Features And Stewardship

Last updated: 2026-05-20

Phase status: FUTURE ROADMAP. This document describes plausible post-1.0 work. It is not a commitment to deliver every item.

Phase 004 owns forward-looking improvements after the 1.0 local utility, web console, Claude Skill distribution, and GitHub contribution scaffolding are in place.

Status legend:

- `[TODO]` Proposed but not started.
- `[CANDIDATE]` Worth exploring before implementation.
- `[GATE]` Required before a larger category of work proceeds.

## Objective 1: Improve Visual Fidelity Predictably

Make parity work systematic rather than ad hoc.

Key results:

- `[TODO]` Add sanitized fixture boards for each major visual class: text, sticky notes, shapes, frames, cards, images, connectors, containers, and unsupported widgets.
- `[TODO]` Add mapper-specific tests for typography, wrapping, padding, alignment, opacity, line caps, connector joints, grouping, z-order, and parent-relative positioning.
- `[CANDIDATE]` Build a local Lucid JSON inspection tool that summarizes geometry and style deltas without uploading to Lucid.
- `[CANDIDATE]` Add fixture-level report snapshots so fidelity regressions are visible in pull requests.
- `[GATE]` Keep repeated live uploads out of the debug loop. Live Lucid review should remain an acceptance check after local reports and package inspection look reasonable.

## Objective 2: Strengthen Credential And Data Handling

Keep the tool simple while making enterprise operation easier to approve.

Key results:

- `[CANDIDATE]` Add optional macOS Keychain storage for OAuth tokens while preserving `.env` as the transparent fallback.
- `[TODO]` Add documented retention controls for `.migration-runs/`, including list, archive, and delete flows.
- `[TODO]` Add a local-only redaction command for run reports before users attach logs to issues.
- `[TODO]` Add a one-command local privacy audit that checks for `.env`, tokens, run archives, generated packages, logs, PID files, and private URLs before release.
- `[CANDIDATE]` Add a repeatable dependency advisory check, such as `pip-audit` or OSV-Scanner, to local release checks and CI.
- `[CANDIDATE]` Add configurable run archive location and retention policy in the web UI.

## Objective 3: Improve GitHub Release Operations

Make distribution boring and reproducible using standard free GitHub features.

Key results:

- `[DONE]` Use GitHub Actions CI for pull requests and pushes to `main`.
- `[DONE]` Add a tag-triggered GitHub Actions release workflow for unsigned automated packages.
- `[DONE]` Keep `dist/` ignored and treat GitHub Releases as the canonical place for downloadable distribution artifacts.
- `[DONE]` Add checksum manifests next to release archives.
- `[DONE]` Add an automated check that release zip paths contain no colon characters and that `.zip` / `.skill` artifacts are byte-identical.
- `[DONE]` Publish `v1.0.0` through GitHub Releases with locally built and locally signed assets because the release private key is intentionally not stored in CI.
- `[TODO]` Extend future release notes to include source hash, package hash, test status, and security-disposition status in a standard template.

## Objective 4: Mature The Web Console Without Turning It Into SaaS

Improve usability while preserving the single-user localhost model.

Key results:

- `[TODO]` Add safer local run deletion once backend endpoints can distinguish local archive deletion from remote Lucid trash.
- `[TODO]` Add clearer report summaries for users who do not need raw technical output.
- `[CANDIDATE]` Add import/export of configuration minus secrets for support workflows.
- `[CANDIDATE]` Add a local diagnostics page that explains server version, Python version, dependency versions, paths, and readiness without exposing tokens.
- `[GATE]` Do not add multi-user auth, remote hosting, or LAN binding unless the project is explicitly re-scoped.

## Objective 5: Expand Provider And API Resilience

Make provider behavior changes easier to absorb.

Key results:

- `[TODO]` Track Miro and Lucid API assumptions in `docs/APIs/` whenever behavior is discovered or changed.
- `[TODO]` Add tests for provider error classes: rate limit, expired token, insufficient scope, not found, transient failure, malformed response, and payload rejection.
- `[CANDIDATE]` Add retry/backoff where safe for read-only acquisition calls.
- `[CANDIDATE]` Add clearer user-facing recovery for revoked credentials and expired tokens.
- `[GATE]` Any new provider write or delete behavior must be explicit in the UI, documented, and locally testable through mocks.

## Objective 6: Improve Contributor Experience

Make useful pull requests easy to submit and review.

Key results:

- `[TODO]` Keep `CONTRIBUTING.md`, issue templates, pull request template, and changelog current.
- `[TODO]` Keep `skills/miro-to-lucid/backlog/`, `skills/miro-to-lucid/fidelity-gaps/`, and `skills/miro-to-lucid/unsupported/` current as findings move into GitHub Issues and releases.
- `[TODO]` Encourage fixture-backed PRs for fidelity improvements.
- `[TODO]` Prefer small PRs that isolate one mapping class, endpoint contract, or UI behavior.
- `[TODO]` Maintain the policy that security audit concerns are handled in good faith: mitigate, document residual risk, or explain non-applicability.
- `[CANDIDATE]` Add a `make check-release` target that runs tests, syntax checks, package build, filename checks, and leak scans.

## Objective 7: Keep Distribution Agent-Friendly

Preserve the original value of the skill package: a trusted agent can inspect, run, explain, and improve the software.

Key results:

- `[TODO]` Keep `skills/miro-to-lucid/SKILL.md` concise and operational.
- `[TODO]` Keep developer references focused on architecture, API contract, fidelity loop, and operations.
- `[TODO]` Keep source snapshots free of generated state and secrets.
- `[CANDIDATE]` When the GitHub repository is available, consider slimming future skill zips to helper scripts plus a shallow-clone workflow, while retaining an offline source snapshot when internal distribution needs it.
