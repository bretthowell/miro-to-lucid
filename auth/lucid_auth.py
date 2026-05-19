"""Lucid OAuth helpers."""
from __future__ import annotations

from typing import Optional
from urllib.parse import urlencode

import requests

from config import AppConfig, load_config
from errors import ConfigurationError, OAuthError


LUCID_AUTH_URL = "https://lucid.app/oauth2/authorize"
LUCID_TOKEN_URL = "https://api.lucid.co/oauth2/token"
LUCID_SCOPE = "lucidchart.document.content"


def _config(config: Optional[AppConfig]) -> AppConfig:
    return config if config is not None else load_config()


def get_lucid_authorization_url(
    client_id: Optional[str] = None,
    redirect_uri: Optional[str] = None,
    state: Optional[str] = None,
    config: Optional[AppConfig] = None,
) -> str:
    """Generate the Lucid authorization URL for the local OAuth flow."""
    cfg = _config(config)
    resolved_client_id = client_id or cfg.lucid_client_id
    resolved_redirect_uri = redirect_uri or cfg.redirect_uri("lucid")
    if not resolved_client_id:
        raise ConfigurationError("LUCID_CLIENT_ID is required for Lucid OAuth.")

    params = {
        "response_type": "code",
        "client_id": resolved_client_id,
        "redirect_uri": resolved_redirect_uri,
        "scope": LUCID_SCOPE,
    }
    if state:
        params["state"] = state
    return f"{LUCID_AUTH_URL}?{urlencode(params)}"


def exchange_lucid_code_for_token(
    code: str,
    client_id: Optional[str] = None,
    client_secret: Optional[str] = None,
    redirect_uri: Optional[str] = None,
    session: Optional[requests.Session] = None,
    config: Optional[AppConfig] = None,
) -> str:
    """Exchange a Lucid authorization code for a bearer access token.

    Lucid's current public OAuth documentation specifies a JSON request body.
    """
    cfg = _config(config)
    resolved_client_id = client_id or cfg.lucid_client_id
    resolved_secret = client_secret or cfg.lucid_client_secret
    resolved_redirect_uri = redirect_uri or cfg.redirect_uri("lucid")
    if not resolved_client_id or not resolved_secret:
        raise ConfigurationError("LUCID_CLIENT_ID and LUCID_CLIENT_SECRET are required.")

    http = session or requests.Session()
    response = http.post(
        LUCID_TOKEN_URL,
        json={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": resolved_client_id,
            "client_secret": resolved_secret,
            "redirect_uri": resolved_redirect_uri,
        },
        headers={"Accept": "application/json"},
        timeout=cfg.request_timeout_seconds,
    )
    if response.status_code >= 400:
        raise OAuthError(f"Lucid token exchange failed with HTTP {response.status_code}.")
    payload = response.json()
    token = payload.get("access_token")
    if not token:
        raise OAuthError("Lucid token response did not include access_token.")
    return str(token)
