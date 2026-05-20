# Web Console API Contract

Last updated: 2026-05-19

This is the Phase 002 backend contract for the Phase 003 browser UI. The UI designer should treat this as the target shape for state, DAG entities, and action triggers.

The backend is local-only and single-user. All routes are served from `http://localhost:<port>`.

## Contract Rules

- The schema version is `1`.
- JSON timestamps are ISO 8601 strings with local offset when available.
- Server-generated IDs are stable for the current run archive or job.
- OAuth secrets and provider tokens are never returned in full.
- `GET /api/state` returns a per-server write token for the same-origin web UI. Every mutating API request must send it in the `X-Miro-Lucid-Write-Token` header.
- Long-running operations return a job handle immediately.
- Local generation/replay operations must not call Miro or Lucid.
- Upload and verification operations call Lucid only after explicit user action.
- OAuth callback URLs use `localhost`, not `127.0.0.1`.

## Enumerations

### Provider

- `miro`
- `lucid`

### Check Status

- `pass`
- `warn`
- `fail`
- `pending`
- `unknown`

### Run Status

- `source_only`: Miro source snapshot exists; no generated Lucid package yet.
- `generated`: generated Lucid package and report exist; no Lucid upload recorded.
- `uploaded`: at least one Lucid upload URL is recorded.
- `failed`: the latest operation for this run failed.
- `stale`: source exists, but generated artifacts predate a known code/schema version change.

### Artifact Status

- `missing`
- `present`
- `warning`
- `failed`
- `stale`

### Job Type

- `oauth_start`
- `oauth_exchange`
- `list_boards`
- `acquire_snapshot`
- `generate_package`
- `upload_lucid`
- `verify_upload`
- `trash_previous_upload`

### Job Status

- `queued`
- `running`
- `needs_auth`
- `failed`
- `complete`
- `cancelled`

### Graph Node Kind

- `config`
- `external`
- `artifact`
- `job`

### Graph Node Type

- `credential_set`
- `oauth_session`
- `provider_connection`
- `remote_miro_board`
- `source_snapshot`
- `lucid_package`
- `migration_report`
- `lucid_upload`
- `verification_result`
- `operation_job`

### Remote Effect

- `none`
- `miro_read`
- `lucid_write`
- `lucid_read`
- `lucid_trash`

## DAG Model

The UI should model the workflow as data/artifact nodes connected by job/operation nodes.

Canonical graph:

```text
[Config: Miro OAuth App Keys]
  -> [Job: Connect Miro]
  -> [Artifact: Miro Connection]
  -> [Job: List Boards]
  -> [External: Remote Miro Board]
  -> [Job: Acquire Snapshot]
  -> [Artifact: Local Source Snapshot]
  -> [Job: Generate Package]
  -> [Artifact: .lucid Package]
  -> [Artifact: Migration Report]

[Config: Lucid OAuth App Keys]
  -> [Job: Connect Lucid]
  -> [Artifact: Lucid Connection]
  -> [Job: Upload Package]
  -> [Artifact: Lucid Document Upload]
  -> [Job: Verify Upload]
  -> [Artifact: Verification Result]
```

Optional cleanup branch:

```text
[Artifact: Previous Lucid Document Upload]
  -> [Job: Trash Previous Upload]
  -> [Artifact: Trashed Previous Upload Record]
```

Backend entity interpretation:

- `credential_set` nodes describe local `.env` configuration presence, not secret values.
- `provider_connection` nodes describe token presence and last known auth state.
- `remote_miro_board` nodes are remote Miro board records returned by `GET /api/boards`.
- `source_snapshot` nodes are durable local replay directories under `.migration-runs/<run-id>/source-miro`.
- `lucid_package` nodes are local `.lucid` archives under `.migration-runs/<run-id>/generated-lucid`.
- `migration_report` nodes are local `migration-report.txt` files.
- `lucid_upload` nodes are Lucid document URLs recorded in `manifest.json` or `upload-results.json`.
- `operation_job` nodes are server-managed background jobs.

## Shared Object Schemas

### Check

```json
{
  "id": "miro.credentials",
  "label": "Miro app keys",
  "status": "pass",
  "detail": "Client ID and client secret are present.",
  "action": {
    "label": "Edit keys",
    "href": "#setup",
    "method": "GET"
  }
}
```

`action` may be `null`.

### Action

```json
{
  "id": "generate",
  "label": "Generate locally",
  "method": "POST",
  "href": "/api/runs/20260518T170534-my-board/generate",
  "enabled": true,
  "remote_effect": "none",
  "requires_confirm": false,
  "disabled_reason": null
}
```

### Job Summary

```json
{
  "id": "job_20260519T101500_001",
  "type": "generate_package",
  "status": "running",
  "label": "Generating Lucid package",
  "created_at": "2026-05-19T10:15:00-07:00",
  "started_at": "2026-05-19T10:15:00-07:00",
  "finished_at": null,
  "remote_effect": "none",
  "run_id": "20260518T170534-my-board",
  "progress": [
    "Loading Miro replay payloads.",
    "Translating Miro board to Lucid document model."
  ],
  "warnings": [],
  "error": null,
  "result": null,
  "links": {
    "self": "/api/jobs/job_20260519T101500_001"
  }
}
```

### Error

```json
{
  "code": "missing_lucid_token",
  "message": "Lucid is not connected yet.",
  "recoverable": true,
  "details": {
    "required_action": "connect_lucid"
  }
}
```

All error responses use this envelope:

```json
{
  "error": {
    "code": "missing_lucid_token",
    "message": "Lucid is not connected yet.",
    "recoverable": true,
    "details": {}
  }
}
```

## State Schema

### GET /api/state

Returns the complete state needed to render the app after initial load, refresh, or restart.

Response:

```json
{
  "schema": "middleware-miro-lucid.state.v1",
  "generated_at": "2026-05-19T10:15:00-07:00",
  "server": {
    "host": "localhost",
    "port": 8765,
    "base_url": "http://localhost:8765",
    "pid": 12345,
    "started_at": "2026-05-19T10:10:00-07:00",
    "loopback_only": true,
    "write_token_required": true,
    "write_token_header": "X-Miro-Lucid-Write-Token",
    "write_token": "server-random-token"
  },
  "redirect": {
    "host": "localhost",
    "port": 8765,
    "miro_callback_url": "http://localhost:8765/auth/miro/callback",
    "lucid_callback_url": "http://localhost:8765/auth/lucid/callback",
    "valid_for_oauth": true
  },
  "config": {
    "env_file": ".env",
    "migration_runs_dir": ".migration-runs",
    "make_test_temp_dir": "/private/tmp/middleware-miro-lucid-make",
    "miro_allowed_resource_hosts": "",
    "lucid_json_safe_limit_bytes": 1500000,
    "lucid_json_hard_limit_bytes": 2000000,
    "lucid_max_chunks": 5,
    "credentials": {
      "miro_client_id": { "present": true, "masked": "abc...xyz" },
      "miro_client_secret": { "present": true, "masked": "••••••••" },
      "lucid_client_id": { "present": true, "masked": "def...uvw" },
      "lucid_client_secret": { "present": true, "masked": "••••••••" }
    }
  },
  "connections": {
    "miro": {
      "provider": "miro",
      "status": "connected",
      "token_present": true,
      "last_error": null,
      "actions": [
        {
          "id": "connect_miro",
          "label": "Reconnect Miro",
          "method": "POST",
          "href": "/api/oauth/miro/start",
          "enabled": true,
          "remote_effect": "miro_read",
          "requires_confirm": false,
          "disabled_reason": null
        }
      ]
    },
    "lucid": {
      "provider": "lucid",
      "status": "connected",
      "token_present": true,
      "last_error": null,
      "actions": [
        {
          "id": "connect_lucid",
          "label": "Reconnect Lucid",
          "method": "POST",
          "href": "/api/oauth/lucid/start",
          "enabled": true,
          "remote_effect": "lucid_write",
          "requires_confirm": false,
          "disabled_reason": null
        }
      ]
    }
  },
  "storage": {
    "migration_runs_dir": ".migration-runs",
    "migration_runs_dir_abs": "/Users/example/middleware-miro-lucid/.migration-runs",
    "writable": true,
    "run_count": 3,
    "latest_run_id": "20260518T170534-my-board"
  },
  "readiness": [
    {
      "id": "redirect.localhost",
      "label": "OAuth callback host",
      "status": "pass",
      "detail": "Callbacks use localhost.",
      "action": null
    }
  ],
  "runs": [],
  "jobs": [],
  "graph": {
    "nodes": [],
    "edges": []
  }
}
```

`connections.<provider>.status` values:

- `missing_credentials`
- `disconnected`
- `pending`
- `connected`
- `error`

### GET /api/config

Returns only editable non-secret values and masked secret status.

Response:

```json
{
  "schema": "middleware-miro-lucid.config.v1",
  "env_file": ".env",
  "values": {
    "oauth_redirect_host": "localhost",
    "oauth_redirect_port": 8765,
    "migration_runs_dir": ".migration-runs",
    "make_test_temp_dir": "/private/tmp/middleware-miro-lucid-make",
    "miro_allowed_resource_hosts": "",
    "lucid_json_safe_limit_bytes": 1500000,
    "lucid_json_hard_limit_bytes": 2000000
  },
  "secrets": {
    "miro_client_id": { "present": true, "masked": "abc...xyz" },
    "miro_client_secret": { "present": true, "masked": "••••••••" },
    "lucid_client_id": { "present": true, "masked": "def...uvw" },
    "lucid_client_secret": { "present": true, "masked": "••••••••" },
    "miro_access_token": { "present": true, "masked": "••••••••" },
    "lucid_access_token": { "present": true, "masked": "••••••••" }
  }
}
```

### POST /api/config

Updates `.env`. Omitted fields are unchanged. Empty strings are written as empty values, so the UI should omit unchanged secret fields rather than submitting blanks.

Requires header: `X-Miro-Lucid-Write-Token: <server.write_token from GET /api/state>`.

Request:

```json
{
  "values": {
    "oauth_redirect_port": 8765,
    "migration_runs_dir": ".migration-runs",
    "make_test_temp_dir": "/private/tmp/middleware-miro-lucid-make",
    "miro_allowed_resource_hosts": "api.miro.com,cdn.example"
  },
  "secrets": {
    "miro_client_id": "client-id",
    "miro_client_secret": "client-secret",
    "lucid_client_id": "client-id",
    "lucid_client_secret": "client-secret"
  },
  "clear": [
    "miro_access_token"
  ]
}
```

Response: same shape as `GET /api/state`.

## OAuth Trigger Contracts

### POST /api/oauth/{provider}/start

Starts an OAuth session and returns a copyable authorization URL.

Requires header: `X-Miro-Lucid-Write-Token: <server.write_token from GET /api/state>`.

Request:

```json
{
  "force": false,
  "open_browser": false
}
```

Response:

```json
{
  "schema": "middleware-miro-lucid.oauth-start.v1",
  "provider": "miro",
  "session_id": "oauth_miro_20260519T101500_001",
  "status": "pending",
  "authorization_url": "https://miro.com/oauth/authorize?...",
  "callback_url": "http://localhost:8765/auth/miro/callback",
  "expires_at": "2026-05-19T10:20:00-07:00",
  "manual_callback_endpoint": "/api/oauth/miro/callback"
}
```

### GET /auth/{provider}/callback

Browser callback endpoint used by Miro/Lucid. Returns an HTML success/failure page and updates server state.

Query parameters:

- `code`
- `state`
- `error`

### POST /api/oauth/{provider}/callback

Manual fallback for a pasted final callback URL.

Requires header: `X-Miro-Lucid-Write-Token: <server.write_token from GET /api/state>`.

Request:

```json
{
  "callback_url": "http://localhost:8765/auth/miro/callback?code=abc&state=xyz"
}
```

Response: same shape as `GET /api/state`.

## Board Schema

### GET /api/boards

Calls Miro and lists boards visible to the connected user.

Response:

```json
{
  "schema": "middleware-miro-lucid.boards.v1",
  "boards": [
    {
      "id": "example-board-id",
      "name": "Daily Standup",
      "description": null,
      "modified_at": "2026-05-18T12:00:00-07:00",
      "view_link": "https://miro.com/app/board/example-board-id/",
      "remote_effect": "miro_read",
      "actions": [
        {
          "id": "acquire",
          "label": "Acquire snapshot",
          "method": "POST",
          "href": "/api/runs/acquire",
          "enabled": true,
          "remote_effect": "miro_read",
          "requires_confirm": false,
          "disabled_reason": null
        }
      ]
    }
  ]
}
```

## Run Schema

### Run Summary

```json
{
  "id": "20260518T170534-my-board",
  "status": "uploaded",
  "board": {
    "id": "example-board-id",
    "name": "my board"
  },
  "created_at": "2026-05-18T17:05:34-07:00",
  "updated_at": "2026-05-18T17:05:39-07:00",
  "parent_run_id": "20260518T170412-my-board",
  "paths": {
    "run_dir": ".migration-runs/20260518T170534-my-board",
    "source_replay_dir": ".migration-runs/20260518T170534-my-board/source-miro",
    "generated_lucid_dir": ".migration-runs/20260518T170534-my-board/generated-lucid",
    "manifest": ".migration-runs/20260518T170534-my-board/manifest.json",
    "report": ".migration-runs/20260518T170534-my-board/migration-report.txt"
  },
  "artifacts": {
    "source_snapshot": {
      "status": "present",
      "item_count": 78,
      "connector_count": 0,
      "image_count": 2,
      "cached_image_count": 2
    },
    "packages": [
      {
        "status": "present",
        "path": ".migration-runs/20260518T170534-my-board/generated-lucid/01-my-board.lucid",
        "bytes": 24576,
        "sha256": "f6c892575e32da90656b78c3d6efade8bb9cb8c0a0a499a163b4d98cade1609c"
      }
    ],
    "report": {
      "status": "warning",
      "path": ".migration-runs/20260518T170534-my-board/migration-report.txt",
      "pass_count": 7,
      "warn_count": 2,
      "fail_count": 0,
      "approximated_count": 31
    },
    "uploads": [
      {
        "status": "present",
        "url": "https://lucid.app/lucidchart/11111111-2222-3333-4444-555555555555/edit",
        "document_id": "11111111-2222-3333-4444-555555555555",
        "uploaded_at": "2026-05-18T17:05:39-07:00",
        "verification_status": "missing"
      }
    ],
    "verification": {
      "status": "missing",
      "path": null
    }
  },
  "summary": {
    "source_items": 78,
    "generated_shapes": 78,
    "source_connectors": 0,
    "generated_lines": 0,
    "source_item_types": {
      "text": 22,
      "sticky_note": 7
    },
    "generated_shape_types": {
      "text": 22,
      "stickyNote": 7
    }
  },
  "actions": [
    {
      "id": "generate",
      "label": "Regenerate locally",
      "method": "POST",
      "href": "/api/runs/20260518T170534-my-board/generate",
      "enabled": true,
      "remote_effect": "none",
      "requires_confirm": false,
      "disabled_reason": null
    },
    {
      "id": "upload",
      "label": "Upload to Lucid",
      "method": "POST",
      "href": "/api/runs/20260518T170534-my-board/upload",
      "enabled": true,
      "remote_effect": "lucid_write",
      "requires_confirm": true,
      "disabled_reason": null
    }
  ]
}
```

### GET /api/runs

Response:

```json
{
  "schema": "middleware-miro-lucid.runs.v1",
  "runs": []
}
```

`runs` is an array of Run Summary objects.

### GET /api/runs/{run_id}

Response: one Run Summary object.

### GET /api/runs/{run_id}/report

Default response is text/plain containing `migration-report.txt`.

If requested with `Accept: application/json`, response:

```json
{
  "schema": "middleware-miro-lucid.report.v1",
  "run_id": "20260518T170534-my-board",
  "path": ".migration-runs/20260518T170534-my-board/migration-report.txt",
  "text": "MIGRATION FIDELITY REPORT\n=========================\n..."
}
```

## Trigger Contracts

### POST /api/runs/acquire

Downloads a Miro board and creates a source snapshot run. Calls Miro.

Requires header: `X-Miro-Lucid-Write-Token: <server.write_token from GET /api/state>`.

Request:

```json
{
  "board_id": "example-board-id",
  "board_name": "Daily Standup",
  "auto_generate": false
}
```

Response:

```json
{
  "job_id": "job_20260519T101500_001",
  "status": "queued",
  "state_url": "/api/jobs/job_20260519T101500_001",
  "remote_effect": "miro_read"
}
```

Completion result:

```json
{
  "run_id": "20260519T101522-daily-standup",
  "source_replay_dir": ".migration-runs/20260519T101522-daily-standup/source-miro"
}
```

### POST /api/runs/{run_id}/generate

Regenerates from a cached source snapshot. Does not call Miro or Lucid. This creates a new immutable run whose `parent_run_id` is the selected run.

Requires header: `X-Miro-Lucid-Write-Token: <server.write_token from GET /api/state>`.

Request:

```json
{
  "auto_chunk": true,
  "title_suffix": "",
  "dry_run_output": null
}
```

Response:

```json
{
  "job_id": "job_20260519T101700_001",
  "status": "queued",
  "state_url": "/api/jobs/job_20260519T101700_001",
  "remote_effect": "none"
}
```

Completion result:

```json
{
  "source_run_id": "20260519T101522-daily-standup",
  "run_id": "20260519T101704-daily-standup",
  "packages": [
    ".migration-runs/20260519T101704-daily-standup/generated-lucid/01-daily-standup.lucid"
  ],
  "report": ".migration-runs/20260519T101704-daily-standup/migration-report.txt"
}
```

### POST /api/runs/{run_id}/upload

Uploads an existing generated package to Lucid. Calls Lucid. This action requires explicit user confirmation in the UI.

Requires header: `X-Miro-Lucid-Write-Token: <server.write_token from GET /api/state>`.

Request:

```json
{
  "destination_folder": null,
  "title_suffix": " 20260519T101900 parity candidate",
  "verify_after_upload": false,
  "keep_previous_upload": true,
  "force_lucid_oauth": false
}
```

Response:

```json
{
  "job_id": "job_20260519T101900_001",
  "status": "queued",
  "state_url": "/api/jobs/job_20260519T101900_001",
  "remote_effect": "lucid_write"
}
```

Completion result:

```json
{
  "run_id": "20260519T101704-daily-standup",
  "uploaded_urls": [
    "https://lucid.app/lucidchart/11111111-2222-3333-4444-555555555555/edit"
  ],
  "upload_results_path": ".migration-runs/20260519T101704-daily-standup/upload-results.json"
}
```

### POST /api/runs/{run_id}/verify-upload

Performs read-only Lucid metadata/content checks against recorded upload URLs. Calls Lucid.

Requires header: `X-Miro-Lucid-Write-Token: <server.write_token from GET /api/state>`.

Request:

```json
{
  "urls": null
}
```

`urls: null` means verify all URLs recorded for the run.

Response:

```json
{
  "job_id": "job_20260519T102000_001",
  "status": "queued",
  "state_url": "/api/jobs/job_20260519T102000_001",
  "remote_effect": "lucid_read"
}
```

Completion result:

```json
{
  "run_id": "20260519T101704-daily-standup",
  "verification_path": ".migration-runs/20260519T101704-daily-standup/post-upload-verification.json",
  "documents": [
    {
      "url": "https://lucid.app/lucidchart/11111111-2222-3333-4444-555555555555/edit",
      "metadata_status": "ok",
      "contents_status": "ok",
      "expected_shapes": 78,
      "observed_shapes": 78,
      "expected_lines": 0,
      "observed_lines": 0
    }
  ]
}
```

### POST /api/runs/{run_id}/trash-previous

Optional cleanup operation. Moves prior migration upload URLs to Lucid trash. Calls Lucid and requires explicit confirmation.

Requires header: `X-Miro-Lucid-Write-Token: <server.write_token from GET /api/state>`.

Request:

```json
{
  "urls": [
    "https://lucid.app/lucidchart/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa/edit"
  ]
}
```

Response:

```json
{
  "job_id": "job_20260519T102100_001",
  "status": "queued",
  "state_url": "/api/jobs/job_20260519T102100_001",
  "remote_effect": "lucid_trash"
}
```

## Job Polling

### GET /api/jobs/{job_id}

Response: Job Summary object.

Completed job example:

```json
{
  "id": "job_20260519T101700_001",
  "type": "generate_package",
  "status": "complete",
  "label": "Generating Lucid package",
  "created_at": "2026-05-19T10:17:00-07:00",
  "started_at": "2026-05-19T10:17:00-07:00",
  "finished_at": "2026-05-19T10:17:04-07:00",
  "remote_effect": "none",
  "run_id": "20260519T101522-daily-standup",
  "progress": [
    "Loading Miro replay payloads.",
    "Translating Miro board to Lucid document model.",
    "Writing run archive."
  ],
  "warnings": [
    "31 item(s) were approximated for Lucid import."
  ],
  "error": null,
  "result": {
    "source_run_id": "20260519T101522-daily-standup",
    "run_id": "20260519T101704-daily-standup",
    "packages": [
      ".migration-runs/20260519T101704-daily-standup/generated-lucid/01-daily-standup.lucid"
    ],
    "report": ".migration-runs/20260519T101704-daily-standup/migration-report.txt"
  },
  "links": {
    "self": "/api/jobs/job_20260519T101700_001",
    "state": "/api/state",
    "run": "/api/runs/20260519T101704-daily-standup"
  }
}
```

## Graph Schema

The `graph` object in `GET /api/state` is normalized so the UI can render a DAG without re-deriving dependencies from runs.

```json
{
  "nodes": [
    {
      "id": "artifact:source:20260519T101522-daily-standup",
      "kind": "artifact",
      "type": "source_snapshot",
      "label": "Local source snapshot",
      "status": "present",
      "run_id": "20260519T101522-daily-standup",
      "remote_effect": "none",
      "summary": {
        "item_count": 78,
        "connector_count": 0
      },
      "actions": [
        {
          "id": "generate",
          "label": "Generate locally",
          "method": "POST",
          "href": "/api/runs/20260519T101522-daily-standup/generate",
          "enabled": true,
          "remote_effect": "none",
          "requires_confirm": false,
          "disabled_reason": null
        }
      ]
    }
  ],
  "edges": [
    {
      "id": "edge:source-to-generate:20260519T101522-daily-standup",
      "from": "artifact:source:20260519T101522-daily-standup",
      "to": "job:generate:20260519T101522-daily-standup",
      "label": "replay source"
    }
  ]
}
```

Graph node `status` uses `Artifact Status` for artifacts and `Job Status` for job nodes.
