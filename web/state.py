"""State, config, and readiness objects for the local web API."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
import os
from pathlib import Path
import secrets
from typing import Mapping, Optional

from config import AppConfig, load_config, write_env_value
from web.run_index import list_runs
from web.security import advertised_base_url


ENV_KEYS = {
    "oauth_redirect_host": "OAUTH_REDIRECT_HOST",
    "oauth_redirect_port": "OAUTH_REDIRECT_PORT",
    "migration_runs_dir": "MIGRATION_RUNS_DIR",
    "make_test_temp_dir": "MAKE_TEST_TEMP_DIR",
    "miro_allowed_resource_hosts": "MIRO_ALLOWED_RESOURCE_HOSTS",
    "lucid_json_safe_limit_bytes": "LUCID_DOCUMENT_JSON_SAFE_LIMIT_BYTES",
    "lucid_json_hard_limit_bytes": "LUCID_DOCUMENT_JSON_HARD_LIMIT_BYTES",
    "lucid_max_chunks": "LUCID_MAX_CHUNKS",
}

SECRET_KEYS = {
    "miro_client_id": "MIRO_CLIENT_ID",
    "miro_client_secret": "MIRO_CLIENT_SECRET",
    "lucid_client_id": "LUCID_CLIENT_ID",
    "lucid_client_secret": "LUCID_CLIENT_SECRET",
    "miro_access_token": "MIRO_ACCESS_TOKEN",
    "lucid_access_token": "LUCID_ACCESS_TOKEN",
}

WRITE_TOKEN_HEADER = "X-Miro-Lucid-Write-Token"


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _parse_env_file(path: str) -> dict[str, str]:
    env_path = Path(path)
    if not env_path.exists():
        return {}
    values: dict[str, str] = {}
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_web_config(env_file_path: str = ".env", *, include_process_env: bool = True) -> AppConfig:
    values = _parse_env_file(env_file_path)
    if include_process_env:
        values.update({key: value for key, value in os.environ.items() if value is not None})
    values.setdefault("ENV_FILE", env_file_path)
    return load_config(values, env_file_path=env_file_path)


def mask_value(value: Optional[str], *, identifier: bool = False) -> dict:
    """Return a presence indicator and a short masked preview only.

    Raw secret values must never leave this module. The SECURITY.md disposition
    explicitly claims that the state and config APIs return masked indicators
    rather than raw credentials; relaxing this defeats that claim. See
    skills/miro-to-lucid/references/security-invariants.md.
    """
    if not value:
        return {"present": False, "masked": None}
    if identifier and len(value) > 8:
        masked = f"{value[:3]}...{value[-3:]}"
    elif identifier and len(value) > 3:
        masked = f"{value[:2]}..."
    else:
        masked = "********"
    return {"present": True, "masked": masked}


def config_payload(config: AppConfig, *, make_test_temp_dir: Optional[str] = None) -> dict:
    make_temp = make_test_temp_dir or os.environ.get(
        "MAKE_TEST_TEMP_DIR", "/private/tmp/middleware-miro-lucid-make"
    )
    return {
        "schema": "middleware-miro-lucid.config.v1",
        "env_file": config.env_file_path,
        "values": {
            "oauth_redirect_host": config.oauth_redirect_host,
            "oauth_redirect_port": config.oauth_redirect_port,
            "migration_runs_dir": config.migration_runs_dir,
            "make_test_temp_dir": make_temp,
            "miro_allowed_resource_hosts": config.miro_allowed_resource_hosts,
            "lucid_json_safe_limit_bytes": config.lucid_json_safe_limit_bytes,
            "lucid_json_hard_limit_bytes": config.lucid_json_hard_limit_bytes,
            "lucid_max_chunks": config.lucid_max_chunks,
        },
        "secrets": {
            "miro_client_id": mask_value(config.miro_client_id, identifier=True),
            "miro_client_secret": mask_value(config.miro_client_secret),
            "lucid_client_id": mask_value(config.lucid_client_id, identifier=True),
            "lucid_client_secret": mask_value(config.lucid_client_secret),
            "miro_access_token": mask_value(config.miro_access_token),
            "lucid_access_token": mask_value(config.lucid_access_token),
        },
    }


def state_config_payload(config: AppConfig, *, make_test_temp_dir: Optional[str] = None) -> dict:
    """Return the contract-specific config object embedded in GET /api/state."""
    make_temp = make_test_temp_dir or os.environ.get(
        "MAKE_TEST_TEMP_DIR", "/private/tmp/middleware-miro-lucid-make"
    )
    return {
        "env_file": config.env_file_path,
        "migration_runs_dir": config.migration_runs_dir,
        "make_test_temp_dir": make_temp,
        "miro_allowed_resource_hosts": config.miro_allowed_resource_hosts,
        "lucid_json_safe_limit_bytes": config.lucid_json_safe_limit_bytes,
        "lucid_json_hard_limit_bytes": config.lucid_json_hard_limit_bytes,
        "lucid_max_chunks": config.lucid_max_chunks,
        "credentials": {
            "miro_client_id": mask_value(config.miro_client_id, identifier=True),
            "miro_client_secret": mask_value(config.miro_client_secret),
            "lucid_client_id": mask_value(config.lucid_client_id, identifier=True),
            "lucid_client_secret": mask_value(config.lucid_client_secret),
        },
    }


def save_config_update(
    config: AppConfig,
    payload: Mapping,
    *,
    include_process_env: bool = True,
) -> AppConfig:
    values = payload.get("values") if isinstance(payload.get("values"), dict) else {}
    secrets = payload.get("secrets") if isinstance(payload.get("secrets"), dict) else {}
    clear = payload.get("clear") if isinstance(payload.get("clear"), list) else []
    env_file = config.env_file_path
    for key, value in values.items():
        env_key = ENV_KEYS.get(str(key))
        if env_key:
            write_env_value(env_file, env_key, str(value))
    for key, value in secrets.items():
        env_key = SECRET_KEYS.get(str(key))
        if env_key:
            write_env_value(env_file, env_key, str(value))
    for key in clear:
        env_key = SECRET_KEYS.get(str(key))
        if env_key:
            write_env_value(env_file, env_key, "")
    return load_web_config(env_file, include_process_env=include_process_env)


def _action(
    action_id: str,
    label: str,
    method: str,
    href: str,
    remote_effect: str,
    *,
    enabled: bool = True,
    requires_confirm: bool = False,
    disabled_reason: Optional[str] = None,
) -> dict:
    return {
        "id": action_id,
        "label": label,
        "method": method,
        "href": href,
        "enabled": enabled,
        "remote_effect": remote_effect,
        "requires_confirm": requires_confirm,
        "disabled_reason": disabled_reason,
    }


def _connection(provider: str, config: AppConfig, oauth_status: dict) -> dict:
    if provider == "miro":
        has_credentials = bool(config.miro_client_id and config.miro_client_secret)
        has_token = bool(config.miro_access_token)
        effect = "miro_read"
    else:
        has_credentials = bool(config.lucid_client_id and config.lucid_client_secret)
        has_token = bool(config.lucid_access_token)
        effect = "lucid_write"
    pending = oauth_status.get(provider, {}).get("status") == "pending"
    last_error = oauth_status.get(provider, {}).get("last_error")
    if last_error:
        status = "error"
    elif pending:
        status = "pending"
    elif not has_credentials:
        status = "missing_credentials"
    elif has_token:
        status = "connected"
    else:
        status = "disconnected"
    return {
        "provider": provider,
        "status": status,
        "token_present": has_token,
        "last_error": last_error,
        "actions": [
            _action(
                f"connect_{provider}",
                f"{'Reconnect' if has_token else 'Connect'} {provider.title()}",
                "POST",
                f"/api/oauth/{provider}/start",
                effect,
                enabled=has_credentials,
                disabled_reason=None if has_credentials else f"{provider.title()} app keys are missing.",
            )
        ],
    }


def _check(
    check_id: str,
    label: str,
    status: str,
    detail: str,
    action: Optional[dict] = None,
) -> dict:
    return {
        "id": check_id,
        "label": label,
        "status": status,
        "detail": detail,
        "action": action,
    }


def readiness(config: AppConfig, *, port: int, make_test_temp_dir: Optional[str] = None) -> list[dict]:
    checks = [
        _check(
            "redirect.localhost",
            "OAuth callback host",
            "pass" if config.oauth_redirect_host == "localhost" else "fail",
            "Callbacks use localhost."
            if config.oauth_redirect_host == "localhost"
            else "Callbacks must use hostname localhost.",
        ),
        _check(
            "redirect.port",
            "OAuth callback port",
            "pass" if int(port) == int(config.oauth_redirect_port) else "warn",
            f"Server is on {port}; configured OAuth redirect port is {config.oauth_redirect_port}.",
        ),
        _check(
            "miro.credentials",
            "Miro app keys",
            "pass" if config.miro_client_id and config.miro_client_secret else "fail",
            "Client ID and client secret are present."
            if config.miro_client_id and config.miro_client_secret
            else "Miro client ID and client secret are required.",
        ),
        _check(
            "lucid.credentials",
            "Lucid app keys",
            "pass" if config.lucid_client_id and config.lucid_client_secret else "fail",
            "Client ID and client secret are present."
            if config.lucid_client_id and config.lucid_client_secret
            else "Lucid client ID and client secret are required.",
        ),
        _check(
            "miro.token",
            "Miro connection",
            "pass" if config.miro_access_token else "pending",
            "Miro access token is present." if config.miro_access_token else "Connect Miro to list boards.",
        ),
        _check(
            "lucid.token",
            "Lucid connection",
            "pass" if config.lucid_access_token else "pending",
            "Lucid access token is present."
            if config.lucid_access_token
            else "Connect Lucid before uploading.",
        ),
    ]
    runs_dir = Path(config.migration_runs_dir)
    try:
        runs_dir.mkdir(parents=True, exist_ok=True)
        writable = os.access(runs_dir, os.W_OK)
    except OSError:
        writable = False
    checks.append(
        _check(
            "storage.runs_writable",
            "Run archive storage",
            "pass" if writable else "fail",
            f"{runs_dir} is writable." if writable else f"{runs_dir} is not writable.",
        )
    )
    temp_dir = Path(
        make_test_temp_dir or os.environ.get("MAKE_TEST_TEMP_DIR", "/private/tmp/middleware-miro-lucid-make")
    )
    try:
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_writable = os.access(temp_dir, os.W_OK)
    except OSError:
        temp_writable = False
    checks.append(
        _check(
            "storage.temp_writable",
            "Temp/log storage",
            "pass" if temp_writable else "fail",
            f"{temp_dir} is writable." if temp_writable else f"{temp_dir} is not writable.",
        )
    )
    checks.append(
        _check(
            "storage.latest_run",
            "Latest run archive",
            "pass" if (runs_dir / "latest-run.txt").exists() else "pending",
            "Latest run pointer exists."
            if (runs_dir / "latest-run.txt").exists()
            else "No migration run has been created yet.",
        )
    )
    return checks


def build_graph(runs: list[dict]) -> dict:
    nodes = [
        {
            "id": "config:miro",
            "kind": "config",
            "type": "credential_set",
            "label": "Miro OAuth app keys",
            "status": "present",
            "remote_effect": "none",
            "summary": {},
            "actions": [],
        },
        {
            "id": "config:lucid",
            "kind": "config",
            "type": "credential_set",
            "label": "Lucid OAuth app keys",
            "status": "present",
            "remote_effect": "none",
            "summary": {},
            "actions": [],
        },
    ]
    edges = []
    for run in runs:
        run_id = run["id"]
        source_id = f"artifact:source:{run_id}"
        package_id = f"artifact:package:{run_id}"
        report_id = f"artifact:report:{run_id}"
        nodes.append(
            {
                "id": source_id,
                "kind": "artifact",
                "type": "source_snapshot",
                "label": "Local source snapshot",
                "status": run["artifacts"]["source_snapshot"]["status"],
                "run_id": run_id,
                "remote_effect": "none",
                "summary": {
                    "item_count": run["artifacts"]["source_snapshot"]["item_count"],
                    "connector_count": run["artifacts"]["source_snapshot"]["connector_count"],
                },
                "actions": [action for action in run["actions"] if action["id"] == "generate"],
            }
        )
        nodes.append(
            {
                "id": package_id,
                "kind": "artifact",
                "type": "lucid_package",
                "label": "Lucid package",
                "status": "present" if run["artifacts"]["packages"] else "missing",
                "run_id": run_id,
                "remote_effect": "none",
                "summary": {"package_count": len(run["artifacts"]["packages"])},
                "actions": [action for action in run["actions"] if action["id"] == "upload"],
            }
        )
        nodes.append(
            {
                "id": report_id,
                "kind": "artifact",
                "type": "migration_report",
                "label": "Migration report",
                "status": run["artifacts"]["report"]["status"],
                "run_id": run_id,
                "remote_effect": "none",
                "summary": {
                    "warn_count": run["artifacts"]["report"]["warn_count"],
                    "fail_count": run["artifacts"]["report"]["fail_count"],
                },
                "actions": [],
            }
        )
        edges.extend(
            [
                {
                    "id": f"edge:source-to-package:{run_id}",
                    "from": source_id,
                    "to": package_id,
                    "label": "generate locally",
                },
                {
                    "id": f"edge:package-to-report:{run_id}",
                    "from": package_id,
                    "to": report_id,
                    "label": "report",
                },
            ]
        )
    return {"nodes": nodes, "edges": edges}


class WebState:
    def __init__(
        self,
        config: AppConfig,
        *,
        port: int,
        started_at: Optional[str] = None,
        include_process_env: bool = True,
        write_token: Optional[str] = None,
    ):
        self.config = replace(config, oauth_redirect_host="localhost", oauth_redirect_port=int(port))
        self.port = int(port)
        self.started_at = started_at or now_iso()
        self.oauth_status: dict[str, dict] = {}
        self.include_process_env = include_process_env
        self.write_token = write_token or secrets.token_urlsafe(32)

    @property
    def base_url(self) -> str:
        return advertised_base_url(self.port)

    def callback_url(self, provider: str) -> str:
        return f"{self.base_url}/auth/{provider}/callback"

    def refresh_config(self) -> AppConfig:
        self.config = replace(
            load_web_config(self.config.env_file_path, include_process_env=self.include_process_env),
            oauth_redirect_host="localhost",
            oauth_redirect_port=self.port,
        )
        return self.config

    def state_payload(self, jobs: list[dict]) -> dict:
        config = self.refresh_config()
        runs = list_runs(config.migration_runs_dir)
        readiness_checks = readiness(config, port=self.port)
        latest_path = Path(config.migration_runs_dir) / "latest-run.txt"
        latest_run_id = None
        if latest_path.exists():
            try:
                latest_run_id = Path(latest_path.read_text(encoding="utf-8").strip()).name
            except OSError:
                latest_run_id = None
        return {
            "schema": "middleware-miro-lucid.state.v1",
            "generated_at": now_iso(),
            "server": {
                "host": "localhost",
                "port": self.port,
                "base_url": self.base_url,
                "pid": os.getpid(),
                "started_at": self.started_at,
                "loopback_only": True,
                "write_token_required": True,
                "write_token_header": WRITE_TOKEN_HEADER,
                "write_token": self.write_token,
            },
            "redirect": {
                "host": "localhost",
                "port": self.port,
                "miro_callback_url": self.callback_url("miro"),
                "lucid_callback_url": self.callback_url("lucid"),
                "valid_for_oauth": True,
            },
            "config": state_config_payload(config),
            "connections": {
                "miro": _connection("miro", config, self.oauth_status),
                "lucid": _connection("lucid", config, self.oauth_status),
            },
            "storage": {
                "migration_runs_dir": config.migration_runs_dir,
                "migration_runs_dir_abs": str(Path(config.migration_runs_dir).resolve()),
                "writable": os.access(Path(config.migration_runs_dir), os.W_OK)
                if Path(config.migration_runs_dir).exists()
                else False,
                "run_count": len(runs),
                "latest_run_id": latest_run_id,
            },
            "readiness": readiness_checks,
            "runs": runs,
            "jobs": jobs,
            "graph": build_graph(runs),
        }
