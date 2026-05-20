"""Application configuration for the Miro to Lucid migration CLI."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Mapping, Optional

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - requirements installs this for users.
    load_dotenv = None


LUCID_DOCUMENT_JSON_SAFE_LIMIT_BYTES = 1_500_000
LUCID_DOCUMENT_JSON_HARD_LIMIT_BYTES = 2_000_000
LUCID_MAX_CHUNKS = 5
TEMP_TITLE_SUFFIX = " [MIGRATION TEMP - PLEASE REVIEW]"
MIGRATION_RUNS_DIR = ".migration-runs"


@dataclass(frozen=True)
class AppConfig:
    miro_client_id: str = ""
    miro_client_secret: str = ""
    lucid_client_id: str = ""
    lucid_client_secret: str = ""
    oauth_redirect_host: str = "localhost"
    oauth_redirect_port: int = 8765
    miro_api_base_url: str = "https://api.miro.com"
    miro_allowed_resource_hosts: str = ""
    lucid_import_url: str = "https://api.lucid.co/documents"
    lucid_api_version: str = "1"
    lucid_json_safe_limit_bytes: int = LUCID_DOCUMENT_JSON_SAFE_LIMIT_BYTES
    lucid_json_hard_limit_bytes: int = LUCID_DOCUMENT_JSON_HARD_LIMIT_BYTES
    lucid_max_chunks: int = LUCID_MAX_CHUNKS
    request_timeout_seconds: float = 30.0
    miro_access_token: Optional[str] = None
    lucid_access_token: Optional[str] = None
    migration_runs_dir: str = MIGRATION_RUNS_DIR
    env_file_path: str = ".env"

    def redirect_uri(self, provider: str) -> str:
        return (
            f"http://{self.oauth_redirect_host}:{self.oauth_redirect_port}"
            f"/auth/{provider}/callback"
        )


def _int_env(env: Mapping[str, str], key: str, default: int) -> int:
    value = env.get(key)
    if value is None or value == "":
        return default
    return int(value)


def _float_env(env: Mapping[str, str], key: str, default: float) -> float:
    value = env.get(key)
    if value is None or value == "":
        return default
    return float(value)


def load_config(
    env: Optional[Mapping[str, str]] = None,
    env_file_path: str = ".env",
) -> AppConfig:
    """Load configuration from `.env` and environment variables."""
    if env is None and load_dotenv is not None:
        load_dotenv(env_file_path)
    source = os.environ if env is None else env
    return AppConfig(
        miro_client_id=source.get("MIRO_CLIENT_ID", ""),
        miro_client_secret=source.get("MIRO_CLIENT_SECRET", ""),
        lucid_client_id=source.get("LUCID_CLIENT_ID", ""),
        lucid_client_secret=source.get("LUCID_CLIENT_SECRET", ""),
        oauth_redirect_host=source.get("OAUTH_REDIRECT_HOST", "localhost"),
        oauth_redirect_port=_int_env(source, "OAUTH_REDIRECT_PORT", 8765),
        miro_api_base_url=source.get("MIRO_API_BASE_URL", "https://api.miro.com"),
        miro_allowed_resource_hosts=source.get("MIRO_ALLOWED_RESOURCE_HOSTS", ""),
        lucid_import_url=source.get("LUCID_IMPORT_URL", "https://api.lucid.co/documents"),
        lucid_api_version=source.get("LUCID_API_VERSION", "1"),
        lucid_json_safe_limit_bytes=_int_env(
            source,
            "LUCID_DOCUMENT_JSON_SAFE_LIMIT_BYTES",
            LUCID_DOCUMENT_JSON_SAFE_LIMIT_BYTES,
        ),
        lucid_json_hard_limit_bytes=_int_env(
            source,
            "LUCID_DOCUMENT_JSON_HARD_LIMIT_BYTES",
            LUCID_DOCUMENT_JSON_HARD_LIMIT_BYTES,
        ),
        lucid_max_chunks=_int_env(source, "LUCID_MAX_CHUNKS", LUCID_MAX_CHUNKS),
        request_timeout_seconds=_float_env(source, "REQUEST_TIMEOUT_SECONDS", 30.0),
        miro_access_token=source.get("MIRO_ACCESS_TOKEN") or None,
        lucid_access_token=source.get("LUCID_ACCESS_TOKEN") or None,
        migration_runs_dir=source.get("MIGRATION_RUNS_DIR", MIGRATION_RUNS_DIR),
        env_file_path=source.get("ENV_FILE", env_file_path),
    )


def write_env_value(env_file_path: str, key: str, value: str) -> None:
    """Create or update a simple `KEY=value` entry in an env file."""
    path = Path(env_file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    replacement = f"{key}={value}"
    updated = False
    new_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#") or "=" not in line:
            new_lines.append(line)
            continue
        existing_key = line.split("=", 1)[0].strip()
        if existing_key == key:
            new_lines.append(replacement)
            updated = True
        else:
            new_lines.append(line)
    if not updated:
        if new_lines and new_lines[-1] != "":
            new_lines.append("")
        new_lines.append(replacement)
    path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
