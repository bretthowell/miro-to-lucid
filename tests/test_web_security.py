from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from config import AppConfig
from web.server import WebRequestHandler, WebService
from web.security import advertised_base_url, is_allowed_host_header, validate_bind_host


def _service(tmp_path: Path) -> WebService:
    config = AppConfig(
        migration_runs_dir=str(tmp_path / "runs"),
        env_file_path=str(tmp_path / ".env"),
        miro_client_id="miro-client",
        miro_client_secret="miro-secret",
    )
    service = WebService(
        config,
        port=0,
        run_inline_jobs=True,
        include_process_env=False,
    )
    return service


def _handler(service: WebService, path: str, payload: dict | None = None, token: str | None = None):
    body = b"" if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Length": str(len(body))}
    if token is not None:
        headers["X-Miro-Lucid-Write-Token"] = token
    handler = object.__new__(WebRequestHandler)
    handler.server = SimpleNamespace(service=service, server_port=service.state.port)
    handler.path = path
    handler.headers = headers
    handler.rfile = BytesIO(body)
    handler.sent_json = None
    handler.sent_text = None

    def send_json(response_payload, status=200):
        handler.sent_json = (int(status), response_payload)

    def send_text(text, *, status=200, content_type="text/plain; charset=utf-8"):
        handler.sent_text = (int(status), text, content_type)

    handler._send_json = send_json
    handler._send_text = send_text
    return handler


def test_validate_bind_host_allows_only_localhost():
    assert validate_bind_host("localhost") == "localhost"

    with pytest.raises(ValueError):
        validate_bind_host("0.0.0.0")

    with pytest.raises(ValueError):
        validate_bind_host("127.0.0.1")


def test_advertised_base_url_always_uses_localhost():
    assert advertised_base_url(8765) == "http://localhost:8765"


def test_host_header_must_match_localhost_port():
    assert is_allowed_host_header("localhost:8765", 8765)
    assert is_allowed_host_header("127.0.0.1:8765", 8765)
    assert not is_allowed_host_header("0.0.0.0:8765", 8765)
    assert not is_allowed_host_header("example.com:8765", 8765)
    assert not is_allowed_host_header("localhost:9999", 8765)


def test_mutating_post_without_write_token_is_rejected(tmp_path):
    handler = _handler(
        _service(tmp_path),
        "/api/config",
        {"values": {"migration_runs_dir": str(tmp_path / "custom-runs")}},
    )

    allowed = WebRequestHandler._check_write_token(handler, "/api/config")

    assert allowed is False
    status, payload = handler.sent_json
    assert status == 403
    assert payload["error"]["code"] == "missing_or_invalid_write_token"


def test_mutating_posts_with_write_token_succeed_for_config_and_job_trigger(tmp_path):
    service = _service(tmp_path)
    state = service.get_state()
    token = state["server"]["write_token"]
    assert state["server"]["write_token_header"] == "X-Miro-Lucid-Write-Token"

    config_handler = _handler(
        service,
        "/api/config",
        {"values": {"migration_runs_dir": str(tmp_path / "custom-runs")}},
        token,
    )
    assert WebRequestHandler._check_write_token(config_handler, "/api/config") is True
    WebRequestHandler._route_post(config_handler)
    config_status, config_payload = config_handler.sent_json

    job_handler = _handler(
        service,
        "/api/runs/acquire",
        {"board_id": "board-1"},
        token,
    )
    assert WebRequestHandler._check_write_token(job_handler, "/api/runs/acquire") is True
    WebRequestHandler._route_post(job_handler)
    job_status, job_payload = job_handler.sent_json

    assert config_status == 200
    assert config_payload["storage"]["migration_runs_dir"] == str(tmp_path / "custom-runs")
    assert job_status == 202
    assert job_payload["remote_effect"] == "miro_read"


def test_oauth_get_callback_is_not_blocked_by_write_token(tmp_path):
    handler = _handler(_service(tmp_path), "/auth/miro/callback?code=abc&state=wrong")

    WebRequestHandler._route_get(handler)

    status, payload, _content_type = handler.sent_text
    assert status == 400
    assert "OAuth state did not match" in payload
