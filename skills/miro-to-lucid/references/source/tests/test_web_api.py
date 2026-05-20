from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime
from urllib.parse import parse_qs, urlparse

import pytest

from config import AppConfig
from migration_report import write_source_snapshot
from miro.models import MiroBoardModel, MiroItem
from tests.conftest import miro_item
from web.jobs import JobError
from web.run_index import list_runs
from web.server import WebService, error_payload
from web.state import load_web_config


def _write_env(tmp_path: Path, **values: str) -> Path:
    env_path = tmp_path / ".env"
    env_path.write_text(
        "\n".join(f"{key}={value}" for key, value in values.items()) + "\n",
        encoding="utf-8",
    )
    return env_path


def _service(tmp_path: Path, **env: str) -> WebService:
    env_path = _write_env(
        tmp_path,
        MIGRATION_RUNS_DIR=str(tmp_path / "runs"),
        **env,
    )
    return WebService(
        load_web_config(str(env_path), include_process_env=False),
        port=8765,
        run_inline_jobs=True,
    )


def _source_run(tmp_path: Path, name: str = "Roadmap") -> str:
    runs_dir = tmp_path / "runs"
    run_dir = runs_dir / "20260519T101500-roadmap"
    source_dir = run_dir / "source-miro"
    board = MiroBoardModel(
        id="board-1",
        name=name,
        items=[MiroItem.from_api(miro_item("s1"))],
        connectors=[],
        raw={"id": "board-1", "name": name},
    )
    write_source_snapshot(board, source_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "manifest.json").write_text(
        json.dumps(
            {
                "board_id": board.id,
                "board_name": board.name,
                "dry_run": True,
                "generated_at": "2026-05-19T10:15:00-07:00",
                "archives": [],
                "report": str((run_dir / "migration-report.txt").resolve()),
                "source_replay_dir": str(source_dir.resolve()),
                "uploaded_urls": [],
                "warnings": [],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return run_dir.name


def test_state_and_config_mask_secrets_and_use_localhost(tmp_path):
    service = _service(
        tmp_path,
        MIRO_CLIENT_ID="miro-client-123",
        MIRO_CLIENT_SECRET="miro-secret",
        LUCID_CLIENT_ID="lucid-client-123",
        LUCID_CLIENT_SECRET="lucid-secret",
        MIRO_ACCESS_TOKEN="miro-token",
        LUCID_ACCESS_TOKEN="lucid-token",
    )

    state = service.get_state()
    config = service.get_config()

    assert state["server"]["host"] == "localhost"
    assert state["redirect"]["miro_callback_url"] == "http://localhost:8765/auth/miro/callback"
    assert state["config"]["env_file"] == str(tmp_path / ".env")
    assert state["config"]["migration_runs_dir"] == str(tmp_path / "runs")
    assert state["config"]["miro_allowed_resource_hosts"] == ""
    assert "credentials" in state["config"]
    assert "schema" not in state["config"]
    assert "values" not in state["config"]
    assert "secrets" not in state["config"]
    assert state["config"]["credentials"]["miro_client_secret"] == {
        "present": True,
        "masked": "********",
    }
    assert config["secrets"]["miro_client_secret"] == {"present": True, "masked": "********"}
    assert "miro-secret" not in json.dumps(state)
    assert "lucid-token" not in json.dumps(config)


def test_post_config_writes_env_without_exposing_secret(tmp_path):
    service = _service(tmp_path)

    state = service.post_config(
        {
            "values": {
                "migration_runs_dir": str(tmp_path / "custom-runs"),
                "miro_allowed_resource_hosts": "api.miro.com,cdn.example",
            },
            "secrets": {"miro_client_id": "new-client", "miro_client_secret": "new-secret"},
        }
    )

    env_text = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "MIRO_CLIENT_ID=new-client" in env_text
    assert "MIRO_CLIENT_SECRET=new-secret" in env_text
    assert "MIRO_ALLOWED_RESOURCE_HOSTS=api.miro.com,cdn.example" in env_text
    assert "MIGRATION_RUNS_DIR=" in env_text
    assert "new-secret" not in json.dumps(state)
    assert state["storage"]["writable"] is True
    runs_writable = next(
        check for check in state["readiness"] if check["id"] == "storage.runs_writable"
    )
    assert runs_writable["status"] == "pass"


def test_oauth_start_callback_and_manual_callback_persist_token(monkeypatch, tmp_path):
    service = _service(
        tmp_path,
        MIRO_CLIENT_ID="miro-client",
        MIRO_CLIENT_SECRET="miro-secret",
    )
    monkeypatch.setattr(
        "web.server.exchange_miro_code_for_token",
        lambda **kwargs: "miro-access-token",
    )

    start = service.start_oauth("miro", {"open_browser": False})
    state = parse_qs(urlparse(start["authorization_url"]).query)["state"][0]
    assert isinstance(start["expires_at"], str)
    assert datetime.fromisoformat(start["expires_at"])
    ok, message = service.finish_oauth("miro", {"code": ["abc"], "state": [state]})

    assert ok is True
    assert "complete" in message.lower()
    assert "MIRO_ACCESS_TOKEN=miro-access-token" in (tmp_path / ".env").read_text(
        encoding="utf-8"
    )

    service.start_oauth("miro", {"open_browser": False})
    state = service.oauth_sessions[next(reversed(service.oauth_sessions))]["state"]
    response = service.manual_oauth_callback(
        "miro",
        {
            "callback_url": f"http://localhost:8765/auth/miro/callback?code=manual&state={state}"
        },
    )
    assert response["connections"]["miro"]["token_present"] is True


def test_oauth_callback_rejects_state_mismatch(tmp_path):
    service = _service(
        tmp_path,
        MIRO_CLIENT_ID="miro-client",
        MIRO_CLIENT_SECRET="miro-secret",
    )
    service.start_oauth("miro", {})

    ok, message = service.finish_oauth("miro", {"code": ["abc"], "state": ["wrong"]})

    assert ok is False
    assert "state" in message.lower()
    assert service.get_state()["connections"]["miro"]["status"] == "error"


def test_run_indexing_sorts_and_reports_source_only_status(tmp_path):
    run_id = _source_run(tmp_path)

    runs = list_runs(tmp_path / "runs")

    assert [run["id"] for run in runs] == [run_id]
    assert runs[0]["status"] == "source_only"
    assert runs[0]["artifacts"]["source_snapshot"]["item_count"] == 1
    assert runs[0]["actions"][0]["href"] == f"/api/runs/{run_id}/generate"


def test_local_generation_dispatch_uses_cached_replay_without_remote_clients(monkeypatch, tmp_path):
    run_id = _source_run(tmp_path)
    service = _service(tmp_path)
    monkeypatch.setattr(
        "web.server.MiroClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("Miro should not be used")),
    )
    monkeypatch.setattr(
        "web.server.LucidClient",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("Lucid should not be used")),
    )

    response = service.generate(run_id, {"auto_chunk": True})
    job = service.get_job(response["job_id"])

    assert response["remote_effect"] == "none"
    assert job["status"] == "complete"
    assert job["result"]["source_run_id"] == run_id
    generated_run = service.get_run(job["result"]["run_id"])
    assert generated_run["status"] == "generated"
    assert generated_run["parent_run_id"] == run_id


def test_upload_dispatch_calls_lucid_only_on_explicit_upload(monkeypatch, tmp_path):
    run_id = _source_run(tmp_path)
    service = _service(tmp_path, LUCID_ACCESS_TOKEN="lucid-token")
    generate_job_id = service.generate(run_id, {"auto_chunk": True})["job_id"]
    generated_run_id = service.get_job(generate_job_id)["result"]["run_id"]
    uploads = []

    class FakeLucidClient:
        def __init__(self, token, *args, **kwargs):
            assert token == "lucid-token"

        def upload_document(self, archive_path, title, folder_id=None):
            uploads.append({"archive_path": archive_path, "title": title, "folder_id": folder_id})
            return "https://lucid.app/lucidchart/bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb/edit"

    monkeypatch.setattr("web.server.LucidClient", FakeLucidClient)

    response = service.upload(generated_run_id, {"destination_folder": "folder"})
    job = service.get_job(response["job_id"])

    assert response["remote_effect"] == "lucid_write"
    assert job["status"] == "complete"
    assert uploads[0]["folder_id"] == "folder"
    assert job["result"]["uploaded_urls"] == [
        "https://lucid.app/lucidchart/bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb/edit"
    ]


def test_error_envelope_shape():
    payload = error_payload("missing_lucid_token", "Lucid is not connected yet.")

    assert payload == {
        "error": {
            "code": "missing_lucid_token",
            "message": "Lucid is not connected yet.",
            "recoverable": True,
            "details": {},
        }
    }


def test_job_failure_reporting_for_missing_lucid_token(tmp_path):
    run_id = _source_run(tmp_path)
    service = _service(tmp_path)
    generated_run_id = service.get_job(service.generate(run_id, {})["job_id"])["result"]["run_id"]

    response = service.upload(generated_run_id, {})
    job = service.get_job(response["job_id"])

    assert job["status"] == "needs_auth"
    assert job["error"]["code"] == "missing_lucid_token"
    assert job["error"]["details"]["required_action"] == "connect_lucid"


def test_direct_board_listing_requires_miro_token(tmp_path):
    service = _service(tmp_path)

    with pytest.raises(JobError) as exc:
        service.list_boards()

    assert exc.value.status == "needs_auth"
    assert exc.value.code == "missing_miro_token"
