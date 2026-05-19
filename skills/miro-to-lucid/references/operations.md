# Operations Reference

## Purpose

The Miro-to-Lucid utility is a local single-user migration console. It runs a Python server on `localhost`, lets the user enter Miro/Lucid OAuth app credentials, saves source snapshots and generated artifacts locally, and uploads to Lucid only when requested.

## Trust Notice

This is an independent local utility. No affiliation, sponsorship, license, endorsement, approval, or warranty by Miro, Lucid, or Lucidchart is implied. Users who create app credentials, authorize OAuth access, or upload content are responsible for complying with the providers' terms and for having rights to access the accounts, boards, documents, and workspaces they use.

If the user wants additional confidence, offer to review the bundled source against their organization's policies or perform a deeper code safety and security review before running it.

## Start

From a project checkout:

```bash
python3 skills/miro-to-lucid/scripts/start_server.py --port 8765
```

From an installed skill:

```bash
python3 /path/to/miro-to-lucid/scripts/start_server.py --project-root /path/to/miro-to-lucid/references/source --port 8765
```

Add `--open-browser` only after asking the user or when they request it.

## Stop

```bash
python3 skills/miro-to-lucid/scripts/stop_server.py
```

The script reads `.miro-to-lucid-server.pid` from the selected project root and sends SIGTERM. If there is no PID file, inspect manually before killing unrelated Python processes.

## Status

```bash
python3 skills/miro-to-lucid/scripts/server_status.py --port 8765
```

Healthy servers return JSON from `/api/state` with:

- `server.base_url`
- `server.write_token`
- `connections.miro.status`
- `connections.lucid.status`
- `storage.run_count`

Do not print token values in user-facing summaries.

## OAuth Notes

Use exact callback URLs from the web UI. They should look like:

```text
http://localhost:<port>/auth/miro/callback
http://localhost:<port>/auth/lucid/callback
```

Use `localhost`, not `127.0.0.1`, in provider app settings.

## Common Local Commands

```bash
make web
make dry-run
make replay-latest
make e2e
pytest
```

`make dry-run` and `make replay-latest` are local generation paths. They should not upload to Lucid.

## Storage

The default state locations are:

- `.env`: credentials, tokens, local configuration.
- `.migration-runs/`: persistent source snapshots, generated packages, reports, upload metadata.
- `MAKE_TEST_TEMP_DIR`: scratch logs and dry-run output, usually `/private/tmp/middleware-miro-lucid-make`.

Do not package or disclose those directories unless the user explicitly asks.
