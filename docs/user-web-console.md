# Local Web Console

The web console is a local-only browser front end for the Miro to Lucid migration utility. It runs on your Mac and exposes the same migration workflow as JSON APIs.

Start it from the project directory:

```bash
python3 -m web.server --port 8765
```

Then open:

```text
http://localhost:8765/
```

The server prints the exact Miro and Lucid OAuth callback URLs on startup. Use those exact URLs in the provider app settings:

```text
http://localhost:8765/auth/miro/callback
http://localhost:8765/auth/lucid/callback
```

If you choose a different port, update both provider app redirect URLs to match that port.

## Workflow

1. Save Miro and Lucid app keys in the config API or `.env`.
2. Start Miro OAuth from the web API and authorize the app.
3. List boards and acquire a source snapshot.
4. Generate the Lucid package locally from the cached snapshot.
5. Read the fidelity report.
6. Upload to Lucid only when you explicitly trigger upload.
7. Optionally run read-only Lucid verification.

Local generation uses the cached `.migration-runs/<run-id>/source-miro` replay files and does not call Miro or Lucid.

## Safety

- The service binds only to `localhost`.
- OAuth callback URLs are advertised with `localhost`, not `127.0.0.1`.
- Secrets and tokens are masked in API responses.
- Lucid upload, verification, and trash actions happen only through explicit endpoints.

