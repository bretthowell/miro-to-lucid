from __future__ import annotations

import pytest

from auth.local_server import OAuthServer
from auth.lucid_auth import exchange_lucid_code_for_token, get_lucid_authorization_url
from auth.miro_auth import exchange_miro_code_for_token, get_miro_authorization_url
from config import AppConfig, load_config, write_env_value
from errors import ConfigurationError, OAuthError
from tests.conftest import FakeResponse, FakeSession


def test_load_config_uses_architect_approved_defaults():
    config = load_config({})

    assert config.oauth_redirect_host == "localhost"
    assert config.oauth_redirect_port == 8765
    assert config.miro_api_base_url == "https://api.miro.com"
    assert config.miro_allowed_resource_hosts == ""
    assert config.lucid_json_safe_limit_bytes == 1_500_000
    assert config.lucid_json_hard_limit_bytes == 2_000_000
    assert config.lucid_max_chunks == 5
    assert config.migration_runs_dir == ".migration-runs"
    assert config.env_file_path == ".env"


def test_load_config_reads_miro_allowed_resource_hosts():
    config = load_config({"MIRO_ALLOWED_RESOURCE_HOSTS": "api.miro.com,cdn.example"})

    assert config.miro_allowed_resource_hosts == "api.miro.com,cdn.example"


def test_write_env_value_adds_and_updates_key(tmp_path):
    env_path = tmp_path / ".env"
    env_path.write_text("MIRO_CLIENT_ID=abc\n# LUCID_ACCESS_TOKEN=old\n", encoding="utf-8")

    write_env_value(str(env_path), "LUCID_ACCESS_TOKEN", "new-token")
    write_env_value(str(env_path), "LUCID_ACCESS_TOKEN", "newer-token")

    content = env_path.read_text(encoding="utf-8")
    assert "MIRO_CLIENT_ID=abc" in content
    assert "# LUCID_ACCESS_TOKEN=old" in content
    assert "LUCID_ACCESS_TOKEN=newer-token" in content
    assert "LUCID_ACCESS_TOKEN=new-token" not in content


def test_redirect_uri_uses_provider_specific_callback_path():
    config = AppConfig(oauth_redirect_port=9999)

    assert config.redirect_uri("miro") == "http://localhost:9999/auth/miro/callback"
    assert config.redirect_uri("lucid") == "http://localhost:9999/auth/lucid/callback"


def test_miro_authorization_url_contains_scope_state_and_redirect():
    url = get_miro_authorization_url(
        client_id="miro-client",
        redirect_uri="http://localhost:8765/auth/miro/callback",
        state="abc",
    )

    assert url.startswith("https://miro.com/oauth/authorize?")
    assert "client_id=miro-client" in url
    assert "response_type=code" in url
    assert "scope=boards%3Aread" in url
    assert "state=abc" in url


def test_lucid_authorization_url_contains_scope_state_and_redirect():
    url = get_lucid_authorization_url(
        client_id="lucid-client",
        redirect_uri="http://localhost:8765/auth/lucid/callback",
        state="state",
    )

    assert url.startswith("https://lucid.app/oauth2/authorize?")
    assert "client_id=lucid-client" in url
    assert "response_type=code" in url
    assert "scope=lucidchart.document.content" in url
    assert "state=state" in url


def test_miro_token_exchange_uses_form_body():
    session = FakeSession([FakeResponse(200, {"access_token": "miro-token"})])

    token = exchange_miro_code_for_token(
        "code",
        client_id="cid",
        client_secret="secret",
        redirect_uri="http://localhost/cb",
        session=session,
        config=AppConfig(),
    )

    assert token == "miro-token"
    call = session.calls[0]
    assert call["url"] == "https://api.miro.com/v1/oauth/token"
    assert call["data"]["grant_type"] == "authorization_code"
    assert call["data"]["code"] == "code"
    assert "json" not in call


def test_lucid_token_exchange_uses_json_body():
    session = FakeSession([FakeResponse(200, {"access_token": "lucid-token"})])

    token = exchange_lucid_code_for_token(
        "code",
        client_id="cid",
        client_secret="secret",
        redirect_uri="http://localhost/cb",
        session=session,
        config=AppConfig(),
    )

    assert token == "lucid-token"
    call = session.calls[0]
    assert call["url"] == "https://api.lucid.co/oauth2/token"
    assert call["json"]["grant_type"] == "authorization_code"
    assert call["json"]["code"] == "code"
    assert "data" not in call


def test_token_exchange_rejects_missing_access_token():
    session = FakeSession([FakeResponse(200, {"token_type": "Bearer"})])

    with pytest.raises(OAuthError):
        exchange_lucid_code_for_token(
            "code",
            client_id="cid",
            client_secret="secret",
            redirect_uri="http://localhost/cb",
            session=session,
            config=AppConfig(),
        )


def test_authorization_url_requires_client_id():
    with pytest.raises(ConfigurationError):
        get_miro_authorization_url(config=AppConfig())


def test_local_server_captures_code_and_validates_state_without_socket_binding():
    server = OAuthServer(
        host="localhost",
        port=0,
        callback_path="/auth/miro/callback",
        expected_state="expected",
        timeout_seconds=2,
    )

    status, _ = server.handle_callback_path("/auth/miro/callback?code=abc123&state=expected")

    assert status == 200
    assert server.wait_for_code() == "abc123"


def test_local_server_accepts_full_callback_url_without_socket_binding():
    server = OAuthServer(
        host="localhost",
        port=0,
        callback_path="/auth/lucid/callback",
        expected_state="expected",
        timeout_seconds=2,
    )

    status, _ = server.handle_callback_url(
        "http://localhost:8088/auth/lucid/callback?code=lucid-code&state=expected"
    )

    assert status == 200
    assert server.wait_for_code() == "lucid-code"


def test_local_server_rejects_state_mismatch_without_socket_binding():
    server = OAuthServer(
        host="localhost",
        port=0,
        callback_path="/auth/lucid/callback",
        expected_state="expected",
        timeout_seconds=2,
    )

    status, _ = server.handle_callback_path("/auth/lucid/callback?code=abc123&state=wrong")

    assert status == 400
    with pytest.raises(OAuthError):
        server.wait_for_code()
