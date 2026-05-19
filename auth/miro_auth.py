"""Miro OAuth helpers."""
from __future__ import annotations

from typing import Optional
from urllib.parse import urlencode

import requests

from config import AppConfig, load_config
from errors import ConfigurationError, OAuthError


MIRO_AUTH_URL = "https://miro.com/oauth/authorize"
MIRO_TOKEN_URL = "https://api.miro.com/v1/oauth/token"
MIRO_SCOPE = "boards:read"


def _config(config: Optional[AppConfig]) -> AppConfig:
    return config if config is not None else load_config()


def get_miro_authorization_url(
    client_id: Optional[str] = None,
    redirect_uri: Optional[str] = None,
    state: Optional[str] = None,
    config: Optional[AppConfig] = None,
) -> str:
    """Generate the Miro authorization URL for the local OAuth flow."""
    cfg = _config(config)
    resolved_client_id = client_id or cfg.miro_client_id
    resolved_redirect_uri = redirect_uri or cfg.redirect_uri("miro")
    if not resolved_client_id:
        raise ConfigurationError("MIRO_CLIENT_ID is required for Miro OAuth.")

    params = {
        "response_type": "code",
        "client_id": resolved_client_id,
        "redirect_uri": resolved_redirect_uri,
        "scope": MIRO_SCOPE,
    }
    if state:
        params["state"] = state
    return f"{MIRO_AUTH_URL}?{urlencode(params)}"


def exchange_miro_code_for_token(
    code: str,
    client_id: Optional[str] = None,
    client_secret: Optional[str] = None,
    redirect_uri: Optional[str] = None,
    session: Optional[requests.Session] = None,
    config: Optional[AppConfig] = None,
) -> str:
    """Exchange a Miro authorization code for a bearer access token."""
    cfg = _config(config)
    resolved_client_id = client_id or cfg.miro_client_id
    resolved_secret = client_secret or cfg.miro_client_secret
    resolved_redirect_uri = redirect_uri or cfg.redirect_uri("miro")
    if not resolved_client_id or not resolved_secret:
        raise ConfigurationError("MIRO_CLIENT_ID and MIRO_CLIENT_SECRET are required.")

    http = session or requests.Session()
    response = http.post(
        MIRO_TOKEN_URL,
        data={
            "client_id": resolved_client_id,
            "client_secret": resolved_secret,
            "code": code,
            "redirect_uri": resolved_redirect_uri,
            "grant_type": "authorization_code",
        },
        headers={"Accept": "application/json"},
        timeout=cfg.request_timeout_seconds,
    )
    if response.status_code >= 400:
        raise OAuthError(f"Miro token exchange failed with HTTP {response.status_code}.")
    payload = response.json()
    token = payload.get("access_token")
    if not token:
        raise OAuthError("Miro token response did not include access_token.")
    return str(token)
