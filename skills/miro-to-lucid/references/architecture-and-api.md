# Architecture And API Reference

## Data Flow

1. Miro OAuth authorizes board read access.
2. Board listing obtains candidate remote boards.
3. Acquisition downloads a source snapshot into `.migration-runs/<run-id>/source-miro`.
4. Local generation translates the snapshot into Lucid Standard Import JSON/package files.
5. The report records pass/warn/fail/approximation details.
6. Explicit upload sends the generated package to Lucid.
7. Optional verification reads Lucid metadata/content.
8. Optional trash moves previous recorded Lucid test uploads to trash.

## Main Modules

- `main.py`: CLI orchestration.
- `config.py`: env/config loading and persistence.
- `auth/`: OAuth flows and callback handling.
- `miro/`: client, extraction, replay, source models, analysis.
- `translator/`: coordinate, style, shape, and connector mapping.
- `lucid/`: Standard Import document model, packager, upload/verify/trash client.
- `web/`: local API server, security, jobs, state model, run index.
- `web/static/`: browser UI.

## Local API Shape

Important endpoints:

- `GET /`: static SPA.
- `GET /api/state`: full UI state, graph, readiness, runs, write-token header.
- `POST /api/config`: save credentials/config.
- `POST /api/oauth/{provider}/start`: start Miro or Lucid OAuth.
- `GET /auth/{provider}/callback`: browser callback target.
- `POST /api/oauth/{provider}/callback`: manual callback paste.
- `GET /api/boards`: list Miro boards.
- `POST /api/runs/acquire`: create a local source snapshot job.
- `POST /api/runs/{run_id}/generate`: local package generation.
- `POST /api/runs/{run_id}/upload`: Lucid upload.
- `POST /api/runs/{run_id}/verify-upload`: read-only Lucid verification.
- `POST /api/runs/{run_id}/trash-previous`: explicit Lucid trash action for recorded URLs.
- `GET /api/jobs/{job_id}`: job polling.
- `GET /api/runs/{run_id}/report`: saved report text.

Mutating API routes require the write token from `GET /api/state` in the configured write-token header. Do not bypass this in the UI or tests.

## Miro URL And Token Boundaries

Miro API pagination is accepted only on the configured HTTPS API origin. Binary resource caching sends the Miro bearer token only to the configured API host plus optional comma-separated `MIRO_ALLOWED_RESOURCE_HOSTS`. Untrusted image hosts remain URL-only and are reported as uncached instead of receiving the bearer token.

## DAG Model

The UI presents:

`Live Miro Boards -> Acquire -> Source Snapshots -> Generate -> Generated Packages -> Upload -> Live Lucid Charts`

Config nodes feed the Miro and Lucid list nodes from above.

## Lucid Payload Limit

The implementation treats 1.5 MB as the safe Lucid JSON payload target and 2.0 MB as the hard limit. Oversized documents should be spatially chunked when configured and rejected with clear report output when they cannot be safely chunked.

## Unsupported Miro Widgets

Unsupported elements should not disappear silently. Preserve geometry where possible and generate a clear manual-migration placeholder plus report entries. Missing geometry can be skipped only with explicit report entries.
