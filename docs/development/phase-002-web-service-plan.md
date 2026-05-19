# Phase 002 Plan: Local Web Service And API Contract

Last updated: 2026-05-19

Phase status: IMPLEMENTED AND QA GREEN as of 2026-05-19. This remains the authoritative Phase 002 implementation record until a later amendment is explicitly approved.

Phase 002 owns the local backend service, API schema, job orchestration, run indexing, OAuth callbacks, and developer/operator documentation needed by the browser UI. It may include a deliberately plain browser page for plumbing smoke tests, but it does not own final UI/UX design.

The exact JSON schemas, DAG entity model, and trigger contracts are defined in [`web-console-api-contract.md`](web-console-api-contract.md).

Status legend:

- `[DONE]` Implemented in source code and covered by local tests or QA verification where practical.
- `[DECIDED]` Product or architecture decision accepted as a constraint.
- `[OUT OF SCOPE]` Belongs to another phase.

## Fixed Backend Decisions

- `[DECIDED]` This is a local, single-user utility, not a hosted multi-tenant service.
- `[DECIDED]` The server must only be reachable from the user's own machine.
- `[DECIDED]` OAuth redirect URLs must use the hostname `localhost`, not the literal IP `127.0.0.1`, because provider redirect matching can reject otherwise-equivalent loopback IP URLs.
- `[DECIDED]` The advertised callback URLs are `http://localhost:<port>/auth/<provider>/callback`.
- `[DECIDED]` The implementation must never bind to `0.0.0.0`.
- `[DECIDED]` If the default port is unavailable, the operator/agent may choose another port, but the hostname remains `localhost`.
- `[DECIDED]` The web service reuses the existing Python migration engine rather than shelling out to the CLI for ordinary operations.
- `[DECIDED]` Long-running operations are represented as jobs and exposed through polling APIs.
- `[DECIDED]` A local generation/replay job must not call Miro or Lucid.
- `[DECIDED]` Upload and verification jobs call Lucid only after explicit user action.
- `[DECIDED]` Brand logos are acceptable for internal employee distribution as comfort/context signals. Asset provenance must be recorded, and the UI must not imply Miro/Lucid endorsement.
- `[OUT OF SCOPE]` The final visual treatment, page composition, typography, and interaction polish belong to Phase 003.

Useful external references:

- Miro OAuth setup: <https://developers.miro.com/docs/getting-started-with-oauth>
- Miro OAuth redirect troubleshooting: <https://developers.miro.com/docs/troubleshooting-oauth20>
- Lucid OAuth client creation: <https://developer.lucid.co/reference/client-creation>
- Lucid OAuth usage: <https://developer.lucid.co/reference/using-oauth-20>
- Lucid Standard Import overview: <https://developer.lucid.co/docs/overview-si>

## Objective 1: Add A Loopback-Only Web Service

Create a small Python web server that exposes the existing migration engine through local JSON APIs.

Key results:

- `[DONE]` Add a `web/` package.
- `[DONE]` Add `web/server.py` using Python stdlib HTTP serving unless a dependency becomes clearly justified.
- `[DONE]` Add a launch command such as `python3 -m web.server --port 8765`.
- `[DONE]` Bind using `localhost` by default.
- `[DONE]` Refuse startup if the selected host is not `localhost`.
- `[DONE]` Reject requests whose `Host` header does not match `localhost:<port>` or an approved local equivalent.
- `[DONE]` Serve static browser assets from `web/static/`.
- `[DONE]` Open the browser only as an optional startup convenience; the server must print the URL in all cases.
- `[DONE]` Add tests proving the server does not advertise or bind a public network interface.

Implemented files:

- `web/__init__.py`
- `web/server.py`
- `web/security.py`
- `web/state.py`
- `web/jobs.py`
- `web/run_index.py`
- `web/static/index.html`
- `web/static/styles.css`
- `web/static/app.js`
- `web/static/brand/ASSET_SOURCES.md`

## Objective 2: Expose Configuration And Readiness APIs

Let the browser read and repair local setup state without asking the user to edit `.env` by hand.

Key results:

- `[DONE]` `GET /api/state` returns the full normalized state object defined in [`web-console-api-contract.md`](web-console-api-contract.md).
- `[DONE]` `GET /api/config` returns non-secret config values and masked secret presence flags.
- `[DONE]` `POST /api/config` saves client IDs, client secrets, and local settings to `.env`.
- `[DONE]` `.env` writes use existing `write_env_value()` behavior and preserve unrelated entries.
- `[DONE]` Saved tokens and client secrets are never returned to the browser in full.
- `[DONE]` Readiness checks include Miro credentials, Lucid credentials, Miro token, Lucid token, redirect host, redirect port, run archive writability, latest run presence, and temp/log directory writability.
- `[DONE]` Readiness check labels are user-facing and actionable.

## Objective 3: Move OAuth Into The Web Service

Make OAuth browser-native while preserving manual fallback behavior.

Key results:

- `[DONE]` `POST /api/oauth/miro/start` creates an authorization URL and pending state.
- `[DONE]` `POST /api/oauth/lucid/start` creates an authorization URL and pending state.
- `[DONE]` The API always returns the authorization URL for display/copy.
- `[DONE]` Callback endpoints are `GET /auth/miro/callback` and `GET /auth/lucid/callback`.
- `[DONE]` Callback handling verifies OAuth `state`.
- `[DONE]` Successful token exchanges persist tokens to `.env`.
- `[DONE]` Failure states are visible in `/api/state` and job/activity output.
- `[DONE]` `POST /api/oauth/<provider>/callback` supports manual callback URL paste for browser/profile edge cases.

Provider setup guidance to surface through Phase 003:

- Miro redirect URI must exactly match `http://localhost:<port>/auth/miro/callback`.
- Lucid redirect URI must exactly match `http://localhost:<port>/auth/lucid/callback`.
- If the port changes, both provider app settings must be updated or the user must switch back to the registered port.
- Redirect mismatch errors are usually caused by hostname, port, path, scheme, or trailing slash differences.

## Objective 4: Add Run Indexing And Job APIs

Expose the existing archive/replay/upload model as explicit web actions.

Key results:

- `[DONE]` `GET /api/boards` lists Miro boards after Miro authorization.
- `[DONE]` `GET /api/runs` indexes `.migration-runs/*/manifest.json`.
- `[DONE]` Runs are sorted newest-first.
- `[DONE]` Each run exposes board name, board ID, generated time, source status, package status, report status, upload status, warning count, and available actions.
- `[DONE]` `GET /api/runs/<run_id>/report` returns the saved report.
- `[DONE]` `POST /api/runs/acquire` downloads a selected Miro board and creates a source archive.
- `[DONE]` `POST /api/runs/<run_id>/generate` regenerates `.lucid` output from an existing replay snapshot without calling Miro.
- `[DONE]` `POST /api/runs/<run_id>/upload` uploads an existing generated archive to Lucid only after explicit user action.
- `[DONE]` `POST /api/runs/<run_id>/verify-upload` runs read-only Lucid verification when an upload URL exists.
- `[DONE]` Long-running actions return a job ID rather than blocking the browser.
- `[DONE]` `GET /api/jobs/<job_id>` returns job state, progress lines, warnings, errors, and final artifact links.
- `[DONE]` Trigger payloads match [`web-console-api-contract.md`](web-console-api-contract.md).

Remote-call rule:

- Board listing and acquisition call Miro.
- Local generation from a run calls no remote service.
- Upload and verification call Lucid.
- No job retries remote writes in a loop. At most one deliberate token-refresh retry is allowed when Lucid rejects a stored token before creating a document, matching the CLI behavior.

## Objective 5: Provide A Bare API Smoke-Test Page

Provide the minimum browser asset required to exercise the Phase 002 APIs before UX design lands.

Key results:

- `[DONE]` `web/static/index.html` can load and call `GET /api/state`.
- `[DONE]` The smoke page can display raw run/job/config readiness state.
- `[DONE]` The smoke page can trigger acquire, generate, upload, and verify actions.
- `[OUT OF SCOPE]` The smoke page is not the final user experience.
- `[OUT OF SCOPE]` The smoke page does not define final visual layout, copy hierarchy, workflow graphics, or interaction polish.

## Objective 6: Write Backend And Operator Documentation

Consolidate backend/developer material under `docs/development/` and keep non-technical usage docs separate.

Key results:

- `[DONE]` Add or maintain `docs/development/web-console-api-contract.md`.
- `[DONE]` Add `docs/user-web-console.md` for non-technical usage.
- `[DONE]` Add `docs/oauth-app-setup.md` for Miro/Lucid app setup, redirect URIs, scopes, and common mismatch errors.
- `[DONE]` Add `docs/development/fidelity-loop.md` or equivalent developer README material.
- `[DONE]` Add `agent-skill/SKILL.md` describing how an AI agent should start the server, choose a port, open the browser, and guide the user.
- `[DONE]` Add `web/static/brand/ASSET_SOURCES.md` documenting logo source URLs, license/provenance notes, and internal-use assumptions.

## Phase 002 Acceptance Gate

Phase 002 is accepted because:

- `[DONE]` A developer can start the local service at `http://localhost:<port>/`.
- `[DONE]` The service exposes the exact API contract in [`web-console-api-contract.md`](web-console-api-contract.md).
- `[DONE]` The service can save/read config without leaking secrets.
- `[DONE]` The service can complete Miro and Lucid OAuth through callback endpoints.
- `[DONE]` The service can list Miro boards.
- `[DONE]` The service can acquire a board snapshot.
- `[DONE]` The service can generate local artifacts from a cached source snapshot without remote calls.
- `[DONE]` The service can upload generated artifacts to Lucid by explicit request.
- `[DONE]` The service can read and return saved fidelity reports.
- `[DONE]` The service can index run history from disk after restart.
- `[DONE]` Tests cover status, config writes, OAuth state/callback handling, run indexing, local generation dispatch, upload dispatch, error envelopes, and failure reporting.
