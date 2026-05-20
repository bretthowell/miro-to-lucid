---
name: miro-to-lucid
description: Run, support, and refine the local Miro-to-Lucid migration utility. Use when a user needs to start or stop the localhost web console, configure Miro/Lucid OAuth app credentials, migrate boards, replay cached snapshots, inspect migration artifacts, or improve visual fidelity/geometry mapping in the bundled Python source.
---

# Miro To Lucid

Version: `1.0.0-2026-05-20T17:57:46Z`

This skill operates a local-only Python utility that migrates Miro boards to Lucidchart. It exposes a single-user web console on `localhost`, stores source snapshots and generated packages on disk, and calls Lucid only when the user explicitly uploads or verifies.

Copyright 2026 Brett Howell. Licensed under the MIT License in `LICENSE`. Read `SECURITY.md` for the current developer security disposition and source hash.

Project support, bugs, fidelity gaps, and contributions should go through GitHub Issues and Pull Requests after publication. Professional non-project contact is Brett Howell on LinkedIn: <https://www.linkedin.com/in/bretthowell1/>.

## Invocation Notice

In the first exchange, keep the notice brief and practical:

This is an independent local utility, not affiliated with or approved by Miro, Lucid, or Lucidchart. Provider app credentials, OAuth authorization, uploads, and account access remain subject to those providers' terms and to the user's own access rights. The software is provided without warranty. The full source is bundled so a trusted agent can inspect, run, verify, and modify it.

If the user wants additional confidence before use, offer to perform either:

- an organization-policy risk assessment of the bundled source and runtime behavior; or
- a deeper code safety and security review.

Do not present this as a blocker. It is an optional review path for users who want it.

## Source Location

Prefer the user's active checkout if it contains `web/server.py` and `main.py`. If no checkout is available, use the bundled source snapshot at:

`references/source/`

After `https://github.com/bretthowell/miro-to-lucid` is published, prefer a shallow clone for contribution work:

```bash
git clone --depth 1 https://github.com/bretthowell/miro-to-lucid.git
```

Use the bundled snapshot as an offline fallback. Read `references/source-origin.md` before preparing patches or pull requests.

For contribution hygiene, PR expectations, and security-audit handling policy, read `references/source/CONTRIBUTING.md`.

Do not copy or expose `.env`, OAuth tokens, `.migration-runs/`, temp logs, or live migration artifacts unless the user explicitly asks.

## Start The Web Console

Use the helper script unless there is a project-specific reason not to:

```bash
python3 skills/miro-to-lucid/scripts/start_server.py --port 8765
```

If the skill is installed elsewhere and the current directory is not the project root:

```bash
python3 /path/to/miro-to-lucid/scripts/start_server.py --project-root /path/to/project-or-bundled-source --port 8765
```

After startup, offer to open the browser for the user:

```bash
python3 skills/miro-to-lucid/scripts/start_server.py --port 8765 --open-browser
```

Always present URLs as `http://localhost:<port>/`. Do not use `0.0.0.0` or `127.0.0.1` for OAuth callback instructions; providers may reject the IP form even though it resolves locally.

## Stop Or Check The Server

```bash
python3 skills/miro-to-lucid/scripts/server_status.py
python3 skills/miro-to-lucid/scripts/stop_server.py
```

The scripts use a PID file in the selected project root. If the PID file is stale, inspect `localhost:<port>/api/state` or use platform process tools before killing anything manually.

## Guide The User

1. Open the web console.
2. Have the user start with the `Miro Auth` and `Lucid Auth` tabs.
3. Make sure their provider apps use the exact callback URLs shown by the local server.
4. Save Miro and Lucid client IDs/secrets in the UI.
5. Complete OAuth. The UI always shows pasteable authorization links and manual callback fallback.
6. Load Miro boards, acquire the chosen board snapshot, generate locally, review the report, then upload to Lucid only after explicit approval.
7. For customer demos, avoid destructive actions. The UI's list `Remove` and job `Clear` controls are view-local unless an existing explicit backend action says otherwise.

For operational details, read `references/operations.md`.

## Architecture Pointers

- `auth/`: local OAuth server helpers and token handling.
- `miro/`: Miro client, replay support, snapshot extraction, analysis.
- `translator/`: coordinate/style/shape mapping from Miro data into Lucid model objects.
- `lucid/`: Lucid document model, package builder, client upload/verify/trash calls.
- `web/`: localhost API, job queue, run index, static SPA.
- `tests/`: local TDD harness with mocked Miro/Lucid behavior.

For endpoint contracts and the DAG model, read `references/architecture-and-api.md`.

For the load-bearing shape choices that make this project install correctly as an agent skill, read `references/skill-conformance.md`. For the code constructs the SECURITY.md disposition rests on, read `references/security-invariants.md`. Both are stable references; consult them before refactoring SKILL.md frontmatter, the packaging script, the localhost web server, or the provider clients.

For release integrity checks, the Python app does not enforce installation gates. If the user asks, verify downloaded release archives with the published `SHA256SUMS` and optional `SHA256SUMS.sig` using `docs/release-signing.md` in a source checkout, or `references/source/docs/release-signing.md` / `references/source/docs/install.md` inside a packaged skill.

## Known Issues And Open Shape

Before deep debugging unexpected behavior, scan:

- `backlog/README.md`: known engineering defects, edge cases, and refactors. Match by file path or symptom.
- `fidelity-gaps/README.md`: known visual translation losses. Match by visual class such as content, color, shape, size, position, connector, grouping, unsupported fallback, or payload/chunking.
- `unsupported/README.md`: features deliberately not translated, with rationale and workarounds.

If you identify a new finding while working with this skill, add one short file under the appropriate directory using that directory's format, append a one-line index entry, and submit it back through a pull request. Do not overwrite existing entries or include private board data, tokens, logs, or run archives.

## Update Checks

The Python tool itself does not phone home. There is no telemetry, no auto-updater, and no embedded version check at runtime. The skill agent (you) may offer an opt-in update check on the user's behalf under the rules below; do not run any of these checks silently or as a precondition to first use.

When to offer:

- After the user's first successful migration in the current session, or while troubleshooting an issue that may already be fixed upstream. Do not block initial use with an update prompt.
- Respect declines. If the user says "no thanks," "skip updates," or anything equivalent, do not re-ask in the same session.

What to check:

- Public GitHub Release and changelog metadata only, from `https://github.com/bretthowell/miro-to-lucid`. Tag names, release titles, release notes, and the `VERSION` file in the repository default branch.
- Never send tokens, board IDs, file paths, run-archive contents, configuration values, logs, or any user data. The check is one-way: read public metadata, summarize for the user, ask for consent before taking any action.

How to handle local state:

- **Git checkout** (a `.git` directory exists at the project root): treat as developer mode. Do not propose replacing files with a release archive. You may compare the user's `git remote` HEAD to public release history if asked, but commits remain the user's.
- **Clean bundled distribution** (extracted from a release archive, no local edits to bundled files): compare the bundle's `VERSION` to the latest public release. If a meaningful update exists, summarize the version and changelog and ask before downloading or installing anything.
- **Bundled distribution with local modifications**: do not overwrite. Surface the available update and stop, so the user can reconcile manually.

How to handle declines:

- Remember the user's preference for the current session. Do not loop, do not re-ask after every operation.

## Security Posture Refresh

If the user asks for a security posture, risk review, or enterprise readiness check, do not rely only on the bundled `SECURITY.md` date. First inspect the current checkout and dependency set:

- Read `requirements.txt` and compare runtime dependencies against current public advisories from GitHub Security Advisories, OSV, PyPI, or the user's approved source.
- Check whether installed package versions are older than the dependency floors. This distribution does not vendor runtime Python dependencies; they are installed from `requirements.txt`.
- Review local network behavior, token storage, `.env` handling, OAuth callbacks, and generated run artifacts before making a risk statement.
- If network access is unavailable, state that advisory freshness could not be verified and base the opinion only on the bundled source and local package versions.

## Fidelity Refinement Loop

Keep remote service calls scarce. Improve visual parity locally first:

1. Reproduce from a cached Miro snapshot in `.migration-runs/<run-id>/source-miro` or `MAKE_TEST_TEMP_DIR`.
2. Generate local `.lucid` packages and reports without Miro or Lucid calls.
3. Compare source snapshot JSON to generated Lucid JSON/object geometry.
4. Add focused tests for the failing class of fidelity: text, color, shape, size, position, connector, grouping, unsupported fallback, or Lucid payload chunking.
5. Patch the smallest mapping layer that owns the failure.
6. Run the full local test suite.
7. Only after local parity is acceptable, do one live Lucid upload for visual review.

For the established parity process and file ownership hints, read `references/fidelity-refinement.md`.

## Safety Rules

- Never commit or package `.env`, tokens, `.migration-runs/`, temp run archives, or downloaded board content unless explicitly requested.
- Do not add broad network calls. Miro calls are for board listing/acquisition; Lucid calls are for upload/verify/trash only.
- Local generation and replay should not call either service.
- Treat Lucid upload as explicit and final. Confirm with the user before upload/trash operations.
- Preserve the API contract unless the user explicitly approves a backend contract change.
- Do not imply provider affiliation, sponsorship, license, endorsement, approval, or warranty. Keep Miro, Lucid, and Lucidchart references descriptive.
