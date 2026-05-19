# Fidelity Loop

Phase 002 keeps the Phase 001 local-first development loop intact.

## Intended Loop

1. Acquire a Miro board once through `POST /api/runs/acquire`.
2. Keep the source snapshot under `.migration-runs/<run-id>/source-miro`.
3. Run `POST /api/runs/<run-id>/generate` as often as needed.
4. Inspect `.migration-runs/<new-run-id>/migration-report.txt`.
5. Add focused translator tests for any gap.
6. Upload only after local artifacts and reports are worth human Lucid review.

## Remote Call Boundaries

- `GET /api/boards` and `POST /api/runs/acquire` call Miro.
- `POST /api/runs/<run-id>/generate` calls no remote service.
- `POST /api/runs/<run-id>/upload` calls Lucid.
- `POST /api/runs/<run-id>/verify-upload` calls Lucid read APIs.
- `POST /api/runs/<run-id>/trash-previous` calls Lucid trash APIs.

The backend should reuse existing Python functions from `main.py`, `miro/`, `lucid/`, and `migration_report.py` rather than shelling out to the CLI.

## Useful Commands

```bash
python3 -m web.server --port 8765
python3 -m pytest -q tests/test_web_security.py tests/test_web_api.py
python3 -m pytest -q
```

