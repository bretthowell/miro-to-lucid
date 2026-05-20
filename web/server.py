"""Stdlib local HTTP server for the Phase 002 web console backend."""
from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import hmac
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sys
from types import SimpleNamespace
from typing import Any, Callable, Optional
from urllib.parse import parse_qs, unquote, urlparse
import webbrowser

from auth.lucid_auth import exchange_lucid_code_for_token, get_lucid_authorization_url
from auth.miro_auth import exchange_miro_code_for_token, get_miro_authorization_url
from config import AppConfig, write_env_value
from errors import MigrationError, RemoteAuthenticationError
from lucid.client import LucidClient
from main import (
    _create_run_dir,
    _find_previous_uploaded_urls,
    _prepare_documents,
    _trash_previous_uploaded_urls,
    _verify_uploaded_documents,
    _write_dry_run_outputs,
    _write_run_artifacts,
)
from migration_report import write_source_snapshot
from miro.client import MiroClient
from miro.extractor import extract_board
from miro.replay import load_replay_board
from web.jobs import Job, JobError, JobManager, now_iso
from web.run_index import get_run, list_runs
from web.security import advertised_base_url, is_allowed_host_header, validate_bind_host
from web.state import WRITE_TOKEN_HEADER, WebState, config_payload, load_web_config, save_config_update


STATIC_DIR = Path(__file__).with_name("static")
OAUTH_SESSION_SECONDS = 300

# Per-process write-token gating on every mutating route is the CSRF mitigation
# that the SECURITY.md disposition relies on. _check_write_token uses
# hmac.compare_digest deliberately; do not switch to a plain string compare.
# See skills/miro-to-lucid/references/security-invariants.md.
MUTATING_ROUTES = {
    "/api/config",
    "/api/runs/acquire",
}
MUTATING_RUN_ACTIONS = {"generate", "upload", "verify-upload", "trash-previous"}


def error_payload(
    code: str,
    message: str,
    *,
    recoverable: bool = True,
    details: Optional[dict] = None,
) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "recoverable": recoverable,
            "details": details or {},
        }
    }


def _relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def _safe_run_id(run_id: str) -> bool:
    return bool(run_id) and "/" not in run_id and "\\" not in run_id and run_id not in {".", ".."}


def _is_mutating_route(path: str) -> bool:
    if path in MUTATING_ROUTES:
        return True
    if path.startswith("/api/oauth/") and (path.endswith("/start") or path.endswith("/callback")):
        return True
    if path.startswith("/api/runs/"):
        parts = path.strip("/").split("/")
        return len(parts) == 4 and parts[3] in MUTATING_RUN_ACTIONS
    return False


def _job_response(job: Job) -> dict:
    return {
        "job_id": job.id,
        "status": job.status,
        "state_url": f"/api/jobs/{job.id}",
        "remote_effect": job.remote_effect,
    }


class WebService:
    """Route implementation separated from HTTP I/O for focused tests."""

    def __init__(
        self,
        config: Optional[AppConfig] = None,
        *,
        port: int = 8765,
        run_inline_jobs: bool = False,
        include_process_env: Optional[bool] = None,
    ):
        base_config = config or load_web_config()
        use_process_env = config is None if include_process_env is None else include_process_env
        self.state = WebState(base_config, port=port, include_process_env=use_process_env)
        self.jobs = JobManager(run_inline=run_inline_jobs)
        self.oauth_sessions: dict[str, dict] = {}

    @property
    def config(self) -> AppConfig:
        return self.state.refresh_config()

    def get_state(self) -> dict:
        return self.state.state_payload([job.to_dict() for job in self.jobs.list()])

    def get_config(self) -> dict:
        return config_payload(self.config)

    def post_config(self, payload: dict) -> dict:
        self.state.config = replace(
            save_config_update(
                self.config,
                payload,
                include_process_env=self.state.include_process_env,
            ),
            oauth_redirect_host="localhost",
            oauth_redirect_port=self.state.port,
        )
        return self.get_state()

    def start_oauth(self, provider: str, payload: dict) -> dict:
        if provider not in {"miro", "lucid"}:
            raise ValueError("Unsupported OAuth provider.")
        config = self.config
        if provider == "miro" and not (config.miro_client_id and config.miro_client_secret):
            raise JobError("missing_miro_credentials", "Miro client ID and client secret are required.")
        if provider == "lucid" and not (config.lucid_client_id and config.lucid_client_secret):
            raise JobError("missing_lucid_credentials", "Lucid client ID and client secret are required.")
        state = secrets.token_urlsafe(24)
        expires_at = (
            datetime.now(timezone.utc).astimezone() + timedelta(seconds=OAUTH_SESSION_SECONDS)
        ).isoformat(timespec="seconds")
        session_id = f"oauth_{provider}_{now_iso().replace(':', '').replace('-', '')}_{len(self.oauth_sessions) + 1:03d}"
        callback_url = self.state.callback_url(provider)
        url_factory = get_miro_authorization_url if provider == "miro" else get_lucid_authorization_url
        authorization_url = url_factory(redirect_uri=callback_url, state=state, config=config)
        record = {
            "provider": provider,
            "state": state,
            "status": "pending",
            "created_at": now_iso(),
            "expires_at": expires_at,
            "last_error": None,
        }
        self.oauth_sessions[session_id] = record
        self.state.oauth_status[provider] = {
            "status": "pending",
            "session_id": session_id,
            "last_error": None,
        }
        if payload.get("open_browser"):
            webbrowser.open(authorization_url)
        return {
            "schema": "middleware-miro-lucid.oauth-start.v1",
            "provider": provider,
            "session_id": session_id,
            "status": "pending",
            "authorization_url": authorization_url,
            "callback_url": callback_url,
            "expires_at": expires_at,
            "manual_callback_endpoint": f"/api/oauth/{provider}/callback",
        }

    def _pending_oauth(self, provider: str, state: str) -> Optional[dict]:
        for session_id, record in self.oauth_sessions.items():
            if (
                record.get("provider") == provider
                and record.get("state") == state
                and record.get("status") == "pending"
            ):
                record["session_id"] = session_id
                return record
        return None

    def finish_oauth(self, provider: str, query: dict[str, list[str]]) -> tuple[bool, str]:
        state = (query.get("state") or [""])[0]
        code = (query.get("code") or [""])[0]
        remote_error = (query.get("error") or [""])[0]
        if provider not in {"miro", "lucid"}:
            return False, "Unsupported OAuth provider."
        record = self._pending_oauth(provider, state)
        if not record:
            self.state.oauth_status[provider] = {
                "status": "error",
                "last_error": "OAuth state did not match any pending session.",
            }
            return False, "OAuth state did not match any pending session."
        if remote_error:
            record["status"] = "error"
            record["last_error"] = remote_error
            self.state.oauth_status[provider] = {"status": "error", "last_error": remote_error}
            return False, remote_error
        if not code:
            message = "OAuth callback did not include an authorization code."
            record["status"] = "error"
            record["last_error"] = message
            self.state.oauth_status[provider] = {"status": "error", "last_error": message}
            return False, message
        config = self.config
        callback_url = self.state.callback_url(provider)
        exchange = exchange_miro_code_for_token if provider == "miro" else exchange_lucid_code_for_token
        try:
            token = exchange(code=code, redirect_uri=callback_url, config=config)
        except MigrationError as exc:
            message = str(exc)
            record["status"] = "error"
            record["last_error"] = message
            self.state.oauth_status[provider] = {"status": "error", "last_error": message}
            return False, message
        env_key = "MIRO_ACCESS_TOKEN" if provider == "miro" else "LUCID_ACCESS_TOKEN"
        write_env_value(config.env_file_path, env_key, token)
        record["status"] = "complete"
        self.state.oauth_status[provider] = {"status": "complete", "last_error": None}
        self.state.refresh_config()
        return True, f"{provider.title()} OAuth complete. You can return to the web console."

    def manual_oauth_callback(self, provider: str, payload: dict) -> dict:
        callback_url = str(payload.get("callback_url") or "")
        parsed = urlparse(callback_url)
        if parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise JobError(
                "invalid_callback_host",
                "OAuth callback URL must use localhost.",
                details={"callback_url": callback_url},
            )
        success, message = self.finish_oauth(provider, parse_qs(parsed.query))
        if not success:
            raise JobError("oauth_callback_failed", message)
        return self.get_state()

    def list_boards(self) -> dict:
        config = self.config
        if not config.miro_access_token:
            raise JobError(
                "missing_miro_token",
                "Miro is not connected yet.",
                details={"required_action": "connect_miro"},
                status="needs_auth",
            )
        client = MiroClient(
            config.miro_access_token,
            base_url=config.miro_api_base_url,
            timeout_seconds=config.request_timeout_seconds,
        )
        boards = []
        for board in client.list_boards():
            board_id = str(board.get("id") or "")
            boards.append(
                {
                    "id": board_id,
                    "name": board.get("name") or board.get("title") or board_id,
                    "description": board.get("description"),
                    "modified_at": board.get("modifiedAt") or board.get("modified_at"),
                    "view_link": board.get("viewLink") or board.get("view_link"),
                    "remote_effect": "miro_read",
                    "actions": [
                        {
                            "id": "acquire",
                            "label": "Acquire snapshot",
                            "method": "POST",
                            "href": "/api/runs/acquire",
                            "enabled": True,
                            "remote_effect": "miro_read",
                            "requires_confirm": False,
                            "disabled_reason": None,
                        }
                    ],
                }
            )
        return {"schema": "middleware-miro-lucid.boards.v1", "boards": boards}

    def list_runs(self) -> dict:
        return {"schema": "middleware-miro-lucid.runs.v1", "runs": list_runs(self.config.migration_runs_dir)}

    def get_run(self, run_id: str) -> dict:
        run = get_run(self.config.migration_runs_dir, run_id)
        if not run:
            raise FileNotFoundError("Run not found.")
        return run

    def get_report(self, run_id: str) -> tuple[str, Path]:
        run = self.get_run(run_id)
        report = Path(run["paths"]["report"])
        if not report.exists():
            raise FileNotFoundError("Migration report not found.")
        return report.read_text(encoding="utf-8"), report

    def acquire(self, payload: dict) -> dict:
        board_id = str(payload.get("board_id") or "").strip()
        if not board_id:
            raise JobError("missing_board_id", "A Miro board ID is required.", recoverable=True)

        def work(job: Job) -> dict:
            config = self.config
            if not config.miro_access_token:
                raise JobError(
                    "missing_miro_token",
                    "Miro is not connected yet.",
                    details={"required_action": "connect_miro"},
                    status="needs_auth",
                )
            job.add_progress(f"Extracting Miro board {board_id}.")
            client = MiroClient(
                config.miro_access_token,
                base_url=config.miro_api_base_url,
                timeout_seconds=config.request_timeout_seconds,
            )
            board = extract_board(client, board_id)
            if payload.get("board_name"):
                board.name = str(payload["board_name"])
            run_dir = _create_run_dir(board, config)
            source_dir = run_dir / "source-miro"
            write_source_snapshot(board, source_dir)
            manifest = {
                "board_id": board.id,
                "board_name": board.name,
                "dry_run": True,
                "generated_at": now_iso(),
                "archives": [],
                "report": str((run_dir / "migration-report.txt").resolve()),
                "source_replay_dir": str(source_dir.resolve()),
                "uploaded_urls": [],
                "warnings": list(board.warnings),
            }
            (run_dir / "manifest.json").write_text(
                json.dumps(manifest, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            job.add_progress("Wrote cached source snapshot.")
            result = {"run_id": run_dir.name, "source_replay_dir": _relative(source_dir)}
            if payload.get("auto_generate"):
                job.add_warning("auto_generate is ignored by the acquire job; call generate explicitly.")
            return result

        job = self.jobs.submit(
            "acquire_snapshot",
            "Acquiring Miro snapshot",
            "miro_read",
            work,
        )
        return _job_response(job)

    def generate(self, run_id: str, payload: dict) -> dict:
        if not _safe_run_id(run_id):
            raise JobError("invalid_run_id", "Invalid run ID.", recoverable=False)

        def work(job: Job) -> dict:
            config = self.config
            source_run = self.get_run(run_id)
            source_dir = Path(source_run["paths"]["source_replay_dir"])
            if not source_dir.exists():
                raise JobError("missing_source_snapshot", "Cached source snapshot is missing.")
            job.add_progress("Loading Miro replay payloads.")
            board = load_replay_board(str(source_dir), board_id=source_run["board"]["id"] or None)
            args = SimpleNamespace(
                auto_chunk=bool(payload.get("auto_chunk", True)),
                title_suffix=payload.get("title_suffix") or "",
            )
            job.add_progress("Translating Miro board to Lucid document model.")
            documents, warnings = _prepare_documents(board, args, config)
            job.warnings.extend(warnings)
            job.add_progress("Writing run archive.")
            artifacts = _write_run_artifacts(board, documents, warnings, config, dry_run=True)
            manifest = json.loads(artifacts.manifest_path.read_text(encoding="utf-8"))
            manifest["parent_run_id"] = run_id
            artifacts.manifest_path.write_text(
                json.dumps(manifest, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            dry_run_output = payload.get("dry_run_output")
            if dry_run_output:
                report_text = artifacts.report_path.read_text(encoding="utf-8")
                _write_dry_run_outputs(documents, str(dry_run_output), config, report_text)
            return {
                "source_run_id": run_id,
                "run_id": artifacts.run_dir.name,
                "packages": [_relative(path) for path in artifacts.archive_paths],
                "report": _relative(artifacts.report_path),
            }

        job = self.jobs.submit(
            "generate_package",
            "Generating Lucid package",
            "none",
            work,
            run_id=run_id,
        )
        return _job_response(job)

    def upload(self, run_id: str, payload: dict) -> dict:
        if not _safe_run_id(run_id):
            raise JobError("invalid_run_id", "Invalid run ID.", recoverable=False)

        def work(job: Job) -> dict:
            config = self.config
            if payload.get("force_lucid_oauth"):
                raise JobError(
                    "lucid_reconnect_required",
                    "Start Lucid OAuth before forcing a fresh upload token.",
                    details={"required_action": "connect_lucid"},
                    status="needs_auth",
                )
            if not config.lucid_access_token:
                raise JobError(
                    "missing_lucid_token",
                    "Lucid is not connected yet.",
                    details={"required_action": "connect_lucid"},
                    status="needs_auth",
                )
            run = self.get_run(run_id)
            packages = [Path(package["path"]) for package in run["artifacts"]["packages"] if package["status"] == "present"]
            if not packages:
                raise JobError("missing_lucid_package", "No generated .lucid package exists for this run.")
            source_dir = Path(run["paths"]["source_replay_dir"])
            board = load_replay_board(str(source_dir), board_id=run["board"]["id"] or None)
            args = SimpleNamespace(
                auto_chunk=True,
                title_suffix=payload.get("title_suffix") or "",
            )
            documents, warnings = _prepare_documents(board, args, config)
            job.warnings.extend(warnings)
            lucid_client = LucidClient(
                config.lucid_access_token,
                import_url=config.lucid_import_url,
                api_version=config.lucid_api_version,
                timeout_seconds=config.request_timeout_seconds,
            )
            previous_urls = []
            if not payload.get("keep_previous_upload", True):
                previous_urls = _find_previous_uploaded_urls(config)
            uploaded_urls = []
            try:
                for index, archive_path in enumerate(packages, start=1):
                    document = documents[index - 1]
                    job.add_progress(f"Uploading Lucid document {index} of {len(packages)}.")
                    uploaded_urls.append(
                        lucid_client.upload_document(
                            str(archive_path),
                            title=document.title,
                            folder_id=payload.get("destination_folder") or None,
                        )
                    )
            except RemoteAuthenticationError as exc:
                if not uploaded_urls:
                    raise JobError(
                        "lucid_reconnect_required",
                        str(exc),
                        details={"required_action": "connect_lucid"},
                        status="needs_auth",
                    ) from exc
                raise
            run_dir = Path(run["paths"]["run_dir"])
            if payload.get("verify_after_upload"):
                _verify_uploaded_documents(lucid_client, uploaded_urls, documents, warnings, run_dir)
            trashed = []
            if previous_urls and uploaded_urls:
                trashed = _trash_previous_uploaded_urls(lucid_client, previous_urls, uploaded_urls, warnings)
            artifacts = _write_run_artifacts(
                board,
                documents,
                warnings,
                config,
                dry_run=False,
                uploaded_urls=uploaded_urls,
                run_dir=run_dir,
                archive_paths=packages,
            )
            if trashed:
                (artifacts.run_dir / "trashed-previous-uploads.json").write_text(
                    json.dumps({"urls": trashed}, indent=2, sort_keys=True),
                    encoding="utf-8",
                )
            job.warnings[:] = warnings
            return {
                "run_id": run_id,
                "uploaded_urls": uploaded_urls,
                "upload_results_path": _relative(run_dir / "upload-results.json"),
            }

        job = self.jobs.submit(
            "upload_lucid",
            "Uploading Lucid package",
            "lucid_write",
            work,
            run_id=run_id,
        )
        return _job_response(job)

    def verify_upload(self, run_id: str, payload: dict) -> dict:
        if not _safe_run_id(run_id):
            raise JobError("invalid_run_id", "Invalid run ID.", recoverable=False)

        def work(job: Job) -> dict:
            config = self.config
            if not config.lucid_access_token:
                raise JobError(
                    "missing_lucid_token",
                    "Lucid is not connected yet.",
                    details={"required_action": "connect_lucid"},
                    status="needs_auth",
                )
            run = self.get_run(run_id)
            urls = payload.get("urls")
            if urls is None:
                urls = [upload["url"] for upload in run["artifacts"]["uploads"]]
            if not urls:
                raise JobError("missing_upload_url", "No Lucid upload URL is recorded for this run.")
            source_dir = Path(run["paths"]["source_replay_dir"])
            board = load_replay_board(str(source_dir), board_id=run["board"]["id"] or None)
            documents, warnings = _prepare_documents(
                board,
                SimpleNamespace(auto_chunk=True, title_suffix=""),
                config,
            )
            lucid_client = LucidClient(
                config.lucid_access_token,
                import_url=config.lucid_import_url,
                api_version=config.lucid_api_version,
                timeout_seconds=config.request_timeout_seconds,
            )
            run_dir = Path(run["paths"]["run_dir"])
            documents_result = _verify_uploaded_documents(lucid_client, list(urls), documents, warnings, run_dir)
            job.warnings.extend(warnings)
            return {
                "run_id": run_id,
                "verification_path": _relative(run_dir / "post-upload-verification.json"),
                "documents": documents_result,
            }

        job = self.jobs.submit(
            "verify_upload",
            "Verifying Lucid upload",
            "lucid_read",
            work,
            run_id=run_id,
        )
        return _job_response(job)

    def trash_previous(self, run_id: str, payload: dict) -> dict:
        if not _safe_run_id(run_id):
            raise JobError("invalid_run_id", "Invalid run ID.", recoverable=False)

        def work(job: Job) -> dict:
            config = self.config
            if not config.lucid_access_token:
                raise JobError(
                    "missing_lucid_token",
                    "Lucid is not connected yet.",
                    details={"required_action": "connect_lucid"},
                    status="needs_auth",
                )
            urls = [str(url) for url in payload.get("urls") or [] if url]
            if not urls:
                raise JobError("missing_upload_url", "At least one previous Lucid URL is required.")
            lucid_client = LucidClient(
                config.lucid_access_token,
                import_url=config.lucid_import_url,
                api_version=config.lucid_api_version,
                timeout_seconds=config.request_timeout_seconds,
            )
            warnings: list[str] = []
            trashed = _trash_previous_uploaded_urls(lucid_client, urls, [], warnings)
            job.warnings.extend(warnings)
            run = self.get_run(run_id)
            path = Path(run["paths"]["run_dir"]) / "trashed-previous-uploads.json"
            path.write_text(json.dumps({"urls": trashed}, indent=2, sort_keys=True), encoding="utf-8")
            return {"run_id": run_id, "trashed_urls": trashed, "path": _relative(path)}

        job = self.jobs.submit(
            "trash_previous_upload",
            "Trashing previous Lucid upload",
            "lucid_trash",
            work,
            run_id=run_id,
        )
        return _job_response(job)

    def get_job(self, job_id: str) -> dict:
        job = self.jobs.get(job_id)
        if not job:
            raise FileNotFoundError("Job not found.")
        return job.to_dict()


class LocalWebServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address: tuple[str, int], service: WebService):
        self.service = service
        super().__init__(server_address, WebRequestHandler)


class WebRequestHandler(SimpleHTTPRequestHandler):
    server: LocalWebServer

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, text: str, *, status: int = 200, content_type: str = "text/plain; charset=utf-8") -> None:
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status: int, code: str, message: str, *, recoverable: bool = True, details: Optional[dict] = None) -> None:
        self._send_json(error_payload(code, message, recoverable=recoverable, details=details), status)

    def _check_host(self) -> bool:
        if not is_allowed_host_header(self.headers.get("Host"), self.server.server_port):
            self._send_error_json(
                HTTPStatus.FORBIDDEN,
                "invalid_host_header",
                "Host header must target localhost on the selected port.",
                recoverable=False,
            )
            return False
        return True

    def _check_write_token(self, path: str) -> bool:
        if not _is_mutating_route(path):
            return True
        token = self.headers.get(WRITE_TOKEN_HEADER, "")
        expected = self.server.service.state.write_token
        if not token or not hmac.compare_digest(token, expected):
            self._send_error_json(
                HTTPStatus.FORBIDDEN,
                "missing_or_invalid_write_token",
                f"Mutating requests must include a valid {WRITE_TOKEN_HEADER} header.",
                recoverable=False,
            )
            return False
        return True

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or "0")
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self) -> None:
        if not self._check_host():
            return
        try:
            self._route_get()
        except FileNotFoundError as exc:
            self._send_error_json(HTTPStatus.NOT_FOUND, "not_found", str(exc), recoverable=True)
        except JobError as exc:
            status = HTTPStatus.UNAUTHORIZED if exc.status == "needs_auth" else HTTPStatus.BAD_REQUEST
            self._send_json({"error": exc.to_error()}, status)
        except Exception as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, "server_error", str(exc))

    def do_POST(self) -> None:
        if not self._check_host():
            return
        parsed = urlparse(self.path)
        if not self._check_write_token(parsed.path):
            return
        try:
            self._route_post()
        except json.JSONDecodeError:
            self._send_error_json(HTTPStatus.BAD_REQUEST, "invalid_json", "Request body is not valid JSON.")
        except FileNotFoundError as exc:
            self._send_error_json(HTTPStatus.NOT_FOUND, "not_found", str(exc), recoverable=True)
        except JobError as exc:
            status = HTTPStatus.UNAUTHORIZED if exc.status == "needs_auth" else HTTPStatus.BAD_REQUEST
            self._send_json({"error": exc.to_error()}, status)
        except Exception as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, "server_error", str(exc))

    def _route_get(self) -> None:
        service = self.server.service
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/state":
            self._send_json(service.get_state())
            return
        if path == "/api/config":
            self._send_json(service.get_config())
            return
        if path == "/api/boards":
            self._send_json(service.list_boards())
            return
        if path == "/api/runs":
            self._send_json(service.list_runs())
            return
        if path.startswith("/api/jobs/"):
            self._send_json(service.get_job(unquote(path.rsplit("/", 1)[-1])))
            return
        if path.startswith("/api/runs/") and path.endswith("/report"):
            run_id = unquote(path.split("/")[3])
            text, report_path = service.get_report(run_id)
            if "application/json" in self.headers.get("Accept", ""):
                self._send_json(
                    {
                        "schema": "middleware-miro-lucid.report.v1",
                        "run_id": run_id,
                        "path": _relative(report_path),
                        "text": text,
                    }
                )
            else:
                self._send_text(text)
            return
        if path.startswith("/api/runs/"):
            self._send_json(service.get_run(unquote(path.rsplit("/", 1)[-1])))
            return
        if path.startswith("/auth/") and path.endswith("/callback"):
            provider = path.split("/")[2]
            success, message = service.finish_oauth(provider, parse_qs(parsed.query))
            status = HTTPStatus.OK if success else HTTPStatus.BAD_REQUEST
            self._send_text(
                f"<html><body><h1>{message}</h1></body></html>",
                status=status,
                content_type="text/html; charset=utf-8",
            )
            return
        self._serve_static(path)

    def _route_post(self) -> None:
        service = self.server.service
        parsed = urlparse(self.path)
        path = parsed.path
        payload = self._read_json()
        if path == "/api/config":
            self._send_json(service.post_config(payload))
            return
        if path == "/api/runs/acquire":
            self._send_json(service.acquire(payload), HTTPStatus.ACCEPTED)
            return
        if path.startswith("/api/oauth/") and path.endswith("/start"):
            provider = path.split("/")[3]
            self._send_json(service.start_oauth(provider, payload))
            return
        if path.startswith("/api/oauth/") and path.endswith("/callback"):
            provider = path.split("/")[3]
            self._send_json(service.manual_oauth_callback(provider, payload))
            return
        if path.startswith("/api/runs/"):
            parts = path.strip("/").split("/")
            if len(parts) == 4:
                run_id, action = unquote(parts[2]), parts[3]
                if action == "generate":
                    self._send_json(service.generate(run_id, payload), HTTPStatus.ACCEPTED)
                    return
                if action == "upload":
                    self._send_json(service.upload(run_id, payload), HTTPStatus.ACCEPTED)
                    return
                if action == "verify-upload":
                    self._send_json(service.verify_upload(run_id, payload), HTTPStatus.ACCEPTED)
                    return
                if action == "trash-previous":
                    self._send_json(service.trash_previous(run_id, payload), HTTPStatus.ACCEPTED)
                    return
        self._send_error_json(HTTPStatus.NOT_FOUND, "not_found", "Route not found.")

    def _serve_static(self, path: str) -> None:
        requested = "index.html" if path in {"", "/"} else path.lstrip("/")
        target = (STATIC_DIR / requested).resolve()
        try:
            target.relative_to(STATIC_DIR.resolve())
        except ValueError:
            self._send_error_json(HTTPStatus.NOT_FOUND, "not_found", "Static asset not found.")
            return
        if not target.is_file():
            self._send_error_json(HTTPStatus.NOT_FOUND, "not_found", "Static asset not found.")
            return
        content_type = "text/html; charset=utf-8"
        if target.suffix == ".css":
            content_type = "text/css; charset=utf-8"
        elif target.suffix == ".js":
            content_type = "application/javascript; charset=utf-8"
        body = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the local Miro to Lucid web service.")
    parser.add_argument("--host", default="localhost", help="Bind host. Must be localhost.")
    parser.add_argument("--port", type=int, default=8765, help="Local port.")
    parser.add_argument("--env-file", default=".env", help="Path to the .env file to read/write.")
    parser.add_argument("--open-browser", action="store_true", help="Open the local console after startup.")
    return parser.parse_args(argv)


def run_server(argv: Optional[list[str]] = None) -> None:
    args = parse_args(argv)
    host = validate_bind_host(args.host)
    config = load_web_config(args.env_file)
    service = WebService(config, port=args.port, include_process_env=True)
    httpd = LocalWebServer((host, args.port), service)
    actual_port = httpd.server_port
    service.state.port = actual_port
    service.state.config = replace(service.state.config, oauth_redirect_host="localhost", oauth_redirect_port=actual_port)
    url = advertised_base_url(actual_port)
    print(f"Local web console: {url}")
    print(f"Miro OAuth callback: {url}/auth/miro/callback")
    print(f"Lucid OAuth callback: {url}/auth/lucid/callback")
    if args.open_browser:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping local web console.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    run_server(sys.argv[1:])
