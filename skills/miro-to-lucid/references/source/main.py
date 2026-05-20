"""
Main entry point for the Miro to Lucidchart Migration Middleware.

Orchestrates the ETL pipeline:
1. Initializes OAuth flows.
2. Prompts user for board selection.
3. Extracts Miro board items.
4. Analyzes payload size (triggers warning/chunking workflow if > 1.5MB).
5. Translates schemas.
6. Packages and uploads to Lucidchart with temporary naming.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import re
import secrets
from typing import Callable, Iterable, List, Optional, Tuple
import webbrowser

from auth.local_server import OAuthServer
from auth.lucid_auth import exchange_lucid_code_for_token, get_lucid_authorization_url
from auth.miro_auth import exchange_miro_code_for_token, get_miro_authorization_url
from config import AppConfig, load_config, write_env_value
from errors import (
    ChunkingError,
    ConfigurationError,
    MigrationError,
    PayloadTooLargeError,
    RemoteAuthenticationError,
)
from lucid.builder import build_document_json
from lucid.client import LucidClient
from lucid.models import LucidDocumentModel
from lucid.packager import create_lucid_archive
from miro import analyzer
from miro.client import MiroClient
from miro.extractor import extract_board
from miro.models import MiroBoardModel, MiroConnector, MiroItem
from miro.replay import load_replay_board
from migration_report import format_migration_report, write_source_snapshot
from translator.core import translate_board


@dataclass(frozen=True)
class PreparedDocument:
    title: str
    document_json: str
    lucid_document: LucidDocumentModel


@dataclass(frozen=True)
class RunArtifacts:
    run_dir: Path
    archive_paths: List[Path]
    report_path: Path
    manifest_path: Path


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Migrate a Miro board to Lucidchart.")
    parser.add_argument("--board-id", help="Miro board ID to migrate without prompting.")
    parser.add_argument(
        "--destination-folder",
        help="Optional Lucid parent folder ID. If omitted, Lucid creates at root.",
    )
    parser.add_argument(
        "--auto-chunk",
        action="store_true",
        help="Automatically split oversized boards when safe spatial chunks are detected.",
    )
    parser.add_argument(
        "--dry-run-output",
        help="Write generated .lucid archive(s) and a warning report to this local path; skip Lucid upload.",
    )
    parser.add_argument(
        "--miro-replay-dir",
        help="Load saved Miro board.json/items.json/connectors.json files instead of calling the Miro API.",
    )
    parser.add_argument(
        "--manual-oauth",
        action="store_true",
        help="Do not open the default browser; prompt for manual callback paste after printing OAuth URLs.",
    )
    parser.add_argument(
        "--title-suffix",
        help="Append text to the Lucid upload title without changing the source board/page title.",
    )
    parser.add_argument(
        "--force-lucid-oauth",
        action="store_true",
        help="Ignore any stored LUCID_ACCESS_TOKEN and perform Lucid OAuth before upload.",
    )
    parser.add_argument(
        "--keep-previous-upload",
        action="store_true",
        help="Do not trash the previously recorded Lucid migration upload after a successful replacement upload.",
    )
    parser.add_argument(
        "--verify-upload",
        action="store_true",
        help="After upload, perform read-only Lucid API checks against the created document(s).",
    )
    return parser.parse_args(argv)


def _require_credentials(config: AppConfig, provider: str) -> None:
    if provider == "miro" and (not config.miro_client_id or not config.miro_client_secret):
        raise ConfigurationError("MIRO_CLIENT_ID and MIRO_CLIENT_SECRET are required.")
    if provider == "lucid" and (not config.lucid_client_id or not config.lucid_client_secret):
        raise ConfigurationError("LUCID_CLIENT_ID and LUCID_CLIENT_SECRET are required.")


def _oauth_flow(
    provider: str,
    config: AppConfig,
    url_factory: Callable[..., str],
    exchange_factory: Callable[..., str],
    manual: bool = False,
) -> str:
    _require_credentials(config, provider)
    state = secrets.token_urlsafe(24)
    server = OAuthServer(
        host=config.oauth_redirect_host,
        port=config.oauth_redirect_port,
        callback_path=f"/auth/{provider}/callback",
        expected_state=state,
        timeout_seconds=300,
    ).start()
    auth_url = url_factory(
        redirect_uri=server.callback_url,
        state=state,
        config=config,
    )
    print(f"{provider.title()} authorization URL:")
    print(auth_url)
    print("")
    if manual:
        print("Paste this URL into the browser/profile that has the correct account.")
        print(
            "After authorizing, either let the browser reach the localhost callback "
            "and press Enter here, or paste the full final localhost callback URL."
        )
        print(f"Local callback listener: {server.callback_url}")
        print("Waiting for manual OAuth callback input...")
        try:
            pasted_callback = input("Callback URL or Enter after success: ").strip()
        except EOFError:
            pasted_callback = ""
            print("No interactive stdin available; waiting for the localhost OAuth callback.")
        if pasted_callback:
            server.handle_callback_url(pasted_callback)
    else:
        print(f"Opening {provider.title()} authorization in your browser...")
        print(
            "If this opens the wrong browser/profile, copy the URL above into the "
            "right browser. If the callback cannot complete, rerun with --manual-oauth."
        )
        webbrowser.open(auth_url)
        print(f"Waiting for OAuth callback on {server.callback_url}...")
    code = server.wait_for_code()
    print(f"{provider.title()} authorization received; exchanging code for token...")
    return exchange_factory(code=code, redirect_uri=server.callback_url, config=config)


def authenticate_miro(config: AppConfig, manual: bool = False) -> str:
    if config.miro_access_token:
        return config.miro_access_token
    return _oauth_flow(
        "miro",
        config,
        get_miro_authorization_url,
        exchange_miro_code_for_token,
        manual=manual,
    )


def authenticate_lucid(config: AppConfig, manual: bool = False, force: bool = False) -> str:
    if config.lucid_access_token and not force:
        print("Using LUCID_ACCESS_TOKEN from environment; skipping Lucid OAuth.")
        return config.lucid_access_token
    token = _oauth_flow(
        "lucid",
        config,
        get_lucid_authorization_url,
        exchange_lucid_code_for_token,
        manual=manual,
    )
    write_env_value(config.env_file_path, "LUCID_ACCESS_TOKEN", token)
    print(f"Saved LUCID_ACCESS_TOKEN to {config.env_file_path} for future runs.")
    return token


def _select_board(client: MiroClient, board_id: Optional[str]) -> str:
    if board_id:
        return board_id
    boards = client.list_boards()
    if not boards:
        raise MigrationError("No Miro boards were returned for this account.")
    print("Available Miro boards:")
    for index, board in enumerate(boards, start=1):
        name = board.get("name") or board.get("title") or board.get("id")
        print(f"{index}. {name} ({board.get('id')})")
    selected = input("Select a board number or paste a board ID: ").strip()
    if selected.isdigit():
        index = int(selected) - 1
        if 0 <= index < len(boards):
            board_id = str(boards[index]["id"])
            print(f"Selected board: {boards[index].get('name') or boards[index].get('title') or board_id}")
            return board_id
    print(f"Selected board ID: {selected}")
    return selected


def _raw_for_chunking(board: MiroBoardModel) -> List[dict]:
    raw = [item.to_raw_dict() for item in board.items]
    for connector in board.connectors:
        payload = dict(connector.raw)
        payload.setdefault("id", connector.id)
        payload["type"] = "connector"
        raw.append(payload)
    return raw


def _board_from_raw_chunk(source: MiroBoardModel, raw_items: Iterable[dict], index: int) -> MiroBoardModel:
    items = []
    connectors = []
    for item_index, payload in enumerate(raw_items):
        if payload.get("type") == "connector":
            connectors.append(MiroConnector.from_api(payload, index=item_index))
        else:
            items.append(MiroItem.from_api(payload, index=item_index))
    title = f"{source.name} - Part {index}"
    return MiroBoardModel(
        id=f"{source.id}-part-{index}",
        name=title,
        items=items,
        connectors=connectors,
        image_assets=dict(source.image_assets),
    )


def _validate_document_size(document_json: str, config: AppConfig) -> int:
    size = len(document_json.encode("utf-8"))
    if size > config.lucid_json_hard_limit_bytes:
        raise PayloadTooLargeError(
            f"document.json is {size} bytes, exceeding hard limit "
            f"{config.lucid_json_hard_limit_bytes} bytes."
        )
    return size


def _upload_lucid_archive(
    lucid_client: LucidClient,
    archive_path: Path,
    board_name: str,
    document_json: str,
    destination_folder: Optional[str],
    config: AppConfig,
) -> str:
    _validate_document_size(document_json, config)
    return lucid_client.upload_document(
        str(archive_path),
        title=board_name,
        folder_id=destination_folder,
    )


def _safe_filename(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip("-._")
    return cleaned.lower() or "import"


def _archive_path_for_output(output_path: Path, title: str, index: int, total: int) -> Path:
    if output_path.suffix == ".lucid":
        if total == 1:
            return output_path
        return output_path.with_name(f"{output_path.stem}-part-{index}.lucid")
    return output_path / f"{index:02d}-{_safe_filename(title)}.lucid"


def _report_path_for_output(output_path: Path) -> Path:
    if output_path.suffix == ".lucid":
        return output_path.with_suffix(".report.md")
    return output_path / "migration-report.md"


def _write_dry_run_outputs(
    documents: List[PreparedDocument],
    output_path: str,
    config: AppConfig,
    report_text: str,
) -> List[str]:
    target = Path(output_path)
    output_dir = target.parent if target.suffix == ".lucid" else target
    output_dir.mkdir(parents=True, exist_ok=True)

    archive_paths: List[Path] = []
    for index, document in enumerate(documents, start=1):
        archive_path = _archive_path_for_output(target, document.title, index, len(documents))
        create_lucid_archive(
            document.document_json,
            str(archive_path),
            hard_limit_bytes=config.lucid_json_hard_limit_bytes,
            image_files=document.lucid_document.image_files,
        )
        archive_paths.append(archive_path)

    report_path = _report_path_for_output(target)
    report_path.write_text(report_text, encoding="utf-8")
    return [str(path) for path in archive_paths] + [str(report_path)]


def _create_run_dir(board: MiroBoardModel, config: AppConfig) -> Path:
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    run_dir = Path(config.migration_runs_dir) / f"{timestamp}-{_safe_filename(board.name)}"
    counter = 2
    while run_dir.exists():
        run_dir = Path(config.migration_runs_dir) / f"{timestamp}-{_safe_filename(board.name)}-{counter}"
        counter += 1
    run_dir.mkdir(parents=True, exist_ok=True)
    latest_path = Path(config.migration_runs_dir) / "latest-run.txt"
    latest_path.parent.mkdir(parents=True, exist_ok=True)
    latest_path.write_text(str(run_dir.resolve()), encoding="utf-8")
    return run_dir


def _write_run_artifacts(
    board: MiroBoardModel,
    documents: List[PreparedDocument],
    warnings: List[str],
    config: AppConfig,
    *,
    dry_run: bool,
    uploaded_urls: Optional[List[str]] = None,
    run_dir: Optional[Path] = None,
    archive_paths: Optional[List[Path]] = None,
) -> RunArtifacts:
    run_dir = run_dir or _create_run_dir(board, config)
    source_dir = run_dir / "source-miro"
    generated_dir = run_dir / "generated-lucid"
    generated_dir.mkdir(parents=True, exist_ok=True)
    write_source_snapshot(board, source_dir)

    if archive_paths is None:
        archive_paths = []
        for index, document in enumerate(documents, start=1):
            document_path = generated_dir / f"{index:02d}-{_safe_filename(document.title)}.document.json"
            document_path.write_text(document.document_json, encoding="utf-8")
            archive_path = generated_dir / f"{index:02d}-{_safe_filename(document.title)}.lucid"
            create_lucid_archive(
                document.document_json,
                str(archive_path),
                hard_limit_bytes=config.lucid_json_hard_limit_bytes,
                image_files=document.lucid_document.image_files,
            )
            archive_paths.append(archive_path)

    lucid_documents = [document.lucid_document for document in documents]
    report_text = format_migration_report(
        board,
        lucid_documents,
        warnings,
        dry_run=dry_run,
        run_dir=run_dir.resolve(),
        archive_paths=[path.resolve() for path in archive_paths],
        uploaded_urls=uploaded_urls,
    )
    report_path = run_dir / "migration-report.txt"
    report_path.write_text(report_text, encoding="utf-8")
    if uploaded_urls:
        (run_dir / "upload-results.json").write_text(
            json.dumps({"urls": uploaded_urls}, indent=2, sort_keys=True),
            encoding="utf-8",
        )
    manifest_path = run_dir / "manifest.json"
    manifest = {
        "board_id": board.id,
        "board_name": board.name,
        "dry_run": dry_run,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "archives": [str(path.resolve()) for path in archive_paths],
        "report": str(report_path.resolve()),
        "source_replay_dir": str(source_dir.resolve()),
        "uploaded_urls": uploaded_urls or [],
        "warnings": warnings,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return RunArtifacts(
        run_dir=run_dir,
        archive_paths=archive_paths,
        report_path=report_path,
        manifest_path=manifest_path,
    )


def _print_report(report_path: Path) -> None:
    print("")
    print(report_path.read_text(encoding="utf-8").rstrip())
    print("")


def _lucid_document_id_from_url(url: str) -> Optional[str]:
    match = re.search(
        r"lucid\.app/(?:lucidchart|lucidspark|documents)/([0-9a-fA-F-]{36})(?:/|$)",
        str(url),
    )
    return match.group(1) if match else None


def _find_previous_uploaded_urls(config: AppConfig) -> List[str]:
    runs_dir = Path(config.migration_runs_dir)
    if not runs_dir.exists():
        return []
    candidates = []
    for manifest_path in runs_dir.glob("*/manifest.json"):
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        urls = [str(url) for url in manifest.get("uploaded_urls") or [] if url]
        if urls:
            candidates.append((manifest_path.parent.name, urls))
    if not candidates:
        return []
    return sorted(candidates, key=lambda item: item[0])[-1][1]


def _trash_previous_uploaded_urls(
    lucid_client: LucidClient,
    previous_urls: List[str],
    new_urls: List[str],
    warnings: List[str],
) -> List[str]:
    new_document_ids = {
        document_id
        for url in new_urls
        if (document_id := _lucid_document_id_from_url(url)) is not None
    }
    trashed_urls: List[str] = []
    for url in previous_urls:
        document_id = _lucid_document_id_from_url(url)
        if not document_id:
            warnings.append(f"Could not trash previous Lucid upload with unrecognized URL: {url}")
            continue
        if document_id in new_document_ids:
            continue
        try:
            lucid_client.trash_document(document_id)
        except MigrationError as exc:
            warnings.append(f"Could not trash previous Lucid upload {url}: {exc}")
            continue
        print(f"Trashed previous Lucid migration document: {url}")
        trashed_urls.append(url)
    return trashed_urls


def _verify_uploaded_documents(
    lucid_client: LucidClient,
    urls: List[str],
    documents: List[PreparedDocument],
    warnings: List[str],
    output_dir: Path,
) -> List[dict]:
    results: List[dict] = []
    for url, document in zip(urls, documents):
        document_id = _lucid_document_id_from_url(url)
        if not document_id:
            warnings.append(f"Could not verify Lucid upload with unrecognized URL: {url}")
            continue
        result = {
            "url": url,
            "document_id": document_id,
            "metadata_status": None,
            "contents_status": None,
            "expected_shapes": sum(len(page.shapes) for page in document.lucid_document.pages),
            "expected_lines": sum(len(page.lines) for page in document.lucid_document.pages),
            "observed_shapes": None,
            "observed_lines": None,
        }
        try:
            metadata = lucid_client.get_document(document_id)
            result["metadata_status"] = "ok"
            result["title"] = metadata.get("title")
            result["canEdit"] = metadata.get("canEdit")
            contents = lucid_client.get_document_contents(document_id)
            result["contents_status"] = "ok"
            observed_shapes = 0
            observed_lines = 0
            for page in contents.get("pages", []):
                items = page.get("items") or {}
                observed_shapes += len(items.get("shapes") or [])
                observed_lines += len(items.get("lines") or [])
            result["observed_shapes"] = observed_shapes
            result["observed_lines"] = observed_lines
            if observed_shapes != result["expected_shapes"]:
                warnings.append(
                    f"Lucid post-upload verification shape count mismatch for {url}: "
                    f"expected {result['expected_shapes']}, observed {observed_shapes}."
                )
            if observed_lines != result["expected_lines"]:
                warnings.append(
                    f"Lucid post-upload verification line count mismatch for {url}: "
                    f"expected {result['expected_lines']}, observed {observed_lines}."
                )
        except MigrationError as exc:
            result["error"] = str(exc)
            warnings.append(f"Lucid post-upload verification failed for {url}: {exc}")
        results.append(result)
    output_path = output_dir / "post-upload-verification.json"
    output_path.write_text(
        json.dumps({"documents": results}, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(f"Post-upload verification written to {output_path}")
    return results


def _load_board(args: argparse.Namespace, config: AppConfig) -> MiroBoardModel:
    replay_dir = getattr(args, "miro_replay_dir", None)
    if replay_dir:
        print(f"Loading Miro replay payloads from {replay_dir}...")
        return load_replay_board(replay_dir, board_id=getattr(args, "board_id", None))

    print("Preparing Miro extraction...")
    miro_token = authenticate_miro(config, manual=getattr(args, "manual_oauth", False))
    miro_client = MiroClient(
        miro_token,
        base_url=config.miro_api_base_url,
        timeout_seconds=config.request_timeout_seconds,
        allowed_resource_hosts=config.miro_allowed_resource_hosts,
    )
    board_id = _select_board(miro_client, getattr(args, "board_id", None))
    print(f"Extracting Miro board {board_id}...")
    return extract_board(miro_client, board_id)


def _prepare_documents(
    board: MiroBoardModel,
    args: argparse.Namespace,
    config: AppConfig,
) -> Tuple[List[PreparedDocument], List[str]]:
    print("Translating Miro board to Lucid document model...")
    document = translate_board(board)
    document_json = build_document_json(document)
    size = len(document_json.encode("utf-8"))
    warnings = list(document.warnings)
    title_suffix = getattr(args, "title_suffix", None) or ""

    if size <= config.lucid_json_safe_limit_bytes:
        _validate_document_size(document_json, config)
        return [
            PreparedDocument(
                title=f"{board.name}{title_suffix}",
                document_json=document_json,
                lucid_document=document,
            )
        ], warnings

    print(
        "Warning: This board is too large to migrate in a single pass "
        f"({size} bytes exceeds {config.lucid_json_safe_limit_bytes} bytes)."
    )
    raw_items = _raw_for_chunking(board)
    if not analyzer.can_spatially_chunk(raw_items, max_chunks=config.lucid_max_chunks):
        raise ChunkingError(
            "Migration aborted. The board layout prevents automated chunking. "
            "Please manually split your Miro board and try again."
        )
    should_chunk = getattr(args, "auto_chunk", False)
    if not should_chunk:
        answer = input(
            "Detected distinct regions. Split this migration into multiple Lucid documents? (Y/N): "
        ).strip().lower()
        should_chunk = answer in {"y", "yes"}
    if not should_chunk:
        raise ChunkingError(
            "Migration aborted. Please manually split your Miro board and try again."
        )

    raw_chunks = analyzer.perform_spatial_chunking(raw_items, max_chunks=config.lucid_max_chunks)
    prepared: List[PreparedDocument] = []
    source_connector_count = len(board.connectors)
    migrated_connector_count = 0
    for index, raw_chunk in enumerate(raw_chunks, start=1):
        print(f"Preparing chunk {index} of {len(raw_chunks)}...")
        chunk_board = _board_from_raw_chunk(board, raw_chunk, index)
        migrated_connector_count += len(chunk_board.connectors)
        chunk_document = translate_board(chunk_board)
        warnings.extend(chunk_document.warnings)
        chunk_json = build_document_json(chunk_document)
        _validate_document_size(chunk_json, config)
        chunk_size = len(chunk_json.encode("utf-8"))
        if chunk_size > config.lucid_json_safe_limit_bytes:
            raise PayloadTooLargeError(
                f"Chunk {index} is still {chunk_size} bytes, exceeding the configured "
                f"safe limit of {config.lucid_json_safe_limit_bytes} bytes."
            )
        prepared.append(
            PreparedDocument(
                title=f"{chunk_board.name}{title_suffix}",
                document_json=chunk_json,
                lucid_document=chunk_document,
            )
        )
    dropped = source_connector_count - migrated_connector_count
    if dropped > 0:
        warnings.append(f"{dropped} cross-chunk connector(s) were dropped.")
    return prepared, warnings


def migrate(args: argparse.Namespace, config: AppConfig) -> List[str]:
    board = _load_board(args, config)
    documents, warnings = _prepare_documents(board, args, config)
    dry_run_output = getattr(args, "dry_run_output", None)
    run_artifacts = _write_run_artifacts(
        board,
        documents,
        warnings,
        config,
        dry_run=bool(dry_run_output),
    )
    if dry_run_output:
        print("Writing dry-run artifacts...")
        report_text = run_artifacts.report_path.read_text(encoding="utf-8")
        outputs = _write_dry_run_outputs(
            documents,
            dry_run_output,
            config,
            report_text,
        )
        _print_dry_run_completion(outputs, warnings)
        print(f"Persistent run archive: {run_artifacts.run_dir.resolve()}")
        _print_report(run_artifacts.report_path)
        return outputs

    previous_uploaded_urls = []
    if not getattr(args, "keep_previous_upload", False):
        previous_uploaded_urls = _find_previous_uploaded_urls(config)
    manual_oauth = getattr(args, "manual_oauth", False)
    if getattr(args, "force_lucid_oauth", False):
        lucid_token = authenticate_lucid(config, manual=manual_oauth, force=True)
    else:
        lucid_token = authenticate_lucid(config, manual=manual_oauth)
    lucid_client = LucidClient(
        lucid_token,
        import_url=config.lucid_import_url,
        api_version=config.lucid_api_version,
        timeout_seconds=config.request_timeout_seconds,
    )
    urls = []
    try:
        for index, document in enumerate(documents, start=1):
            print(f"Uploading Lucid document {index} of {len(documents)}: {document.title}")
            urls.append(
                _upload_lucid_archive(
                    lucid_client,
                    run_artifacts.archive_paths[index - 1],
                    document.title,
                    document.document_json,
                    getattr(args, "destination_folder", None),
                    config,
                )
            )
    except RemoteAuthenticationError:
        if urls:
            raise
        print(
            "Lucid rejected the stored access token before creating a document; "
            "starting Lucid OAuth and retrying once."
        )
        lucid_token = authenticate_lucid(config, manual=manual_oauth, force=True)
        lucid_client = LucidClient(
            lucid_token,
            import_url=config.lucid_import_url,
            api_version=config.lucid_api_version,
            timeout_seconds=config.request_timeout_seconds,
        )
        for index, document in enumerate(documents, start=1):
            print(f"Uploading Lucid document {index} of {len(documents)}: {document.title}")
            urls.append(
                _upload_lucid_archive(
                    lucid_client,
                    run_artifacts.archive_paths[index - 1],
                    document.title,
                    document.document_json,
                    getattr(args, "destination_folder", None),
                    config,
                )
            )
    if getattr(args, "verify_upload", False):
        _verify_uploaded_documents(lucid_client, urls, documents, warnings, run_artifacts.run_dir)
    trashed_previous_urls = _trash_previous_uploaded_urls(
        lucid_client,
        previous_uploaded_urls,
        urls,
        warnings,
    )
    run_artifacts = _write_run_artifacts(
        board,
        documents,
        warnings,
        config,
        dry_run=False,
        uploaded_urls=urls,
        run_dir=run_artifacts.run_dir,
        archive_paths=run_artifacts.archive_paths,
    )
    if trashed_previous_urls:
        (run_artifacts.run_dir / "trashed-previous-uploads.json").write_text(
            json.dumps({"urls": trashed_previous_urls}, indent=2, sort_keys=True),
            encoding="utf-8",
        )
    _print_completion(urls, warnings)
    print(f"Persistent run archive: {run_artifacts.run_dir.resolve()}")
    _print_report(run_artifacts.report_path)
    return urls


def _print_dry_run_completion(outputs: List[str], warnings: List[str]) -> None:
    print("Dry run complete. Generated local artifact(s):")
    for output in outputs:
        print(f"- {output}")
    if warnings:
        print("Warnings:")
        for warning in warnings:
            print(f"- {warning}")
    print("No Lucid upload was attempted.")


def _print_completion(urls: List[str], warnings: List[str]) -> None:
    print("Migration complete. Created temporary Lucid document(s):")
    for url in urls:
        print(f"- {url}")
    if warnings:
        print("Warnings:")
        for warning in warnings:
            print(f"- {warning}")
    print("Please review, rename, and move the generated Lucid document(s).")

def main() -> None:
    """
    Primary execution loop.
    Includes logic for prompting the user if `analyzer` detects an oversized payload.
    Provides final URLs to the generated temporary Lucid documents.
    """
    args = parse_args()
    config = load_config()
    try:
        migrate(args, config)
    except MigrationError as exc:
        raise SystemExit(str(exc)) from exc

if __name__ == "__main__":
    main()
