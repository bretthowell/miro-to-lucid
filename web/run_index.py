"""Index persistent migration run archives for the web API."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Optional


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def _file_status(path: Path) -> str:
    return "present" if path.exists() else "missing"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_source_counts(source_dir: Path) -> dict:
    items_path = source_dir / "items.json"
    connectors_path = source_dir / "connectors.json"
    images_dir = source_dir / "images"
    items = []
    connectors = []
    if items_path.exists():
        payload = _read_json(items_path)
        items = payload if isinstance(payload, list) else payload.get("data", [])
    if connectors_path.exists():
        payload = _read_json(connectors_path)
        connectors = payload if isinstance(payload, list) else payload.get("data", [])
    image_items = [
        item for item in items if isinstance(item, dict) and item.get("type") == "image"
    ]
    return {
        "status": "present" if source_dir.exists() and items_path.exists() else "missing",
        "item_count": len(items) if isinstance(items, list) else 0,
        "connector_count": len(connectors) if isinstance(connectors, list) else 0,
        "image_count": len(image_items),
        "cached_image_count": len(list(images_dir.iterdir())) if images_dir.is_dir() else 0,
    }


def _parse_report(path: Path) -> dict:
    if not path.exists():
        return {
            "status": "missing",
            "path": _rel(path),
            "pass_count": 0,
            "warn_count": 0,
            "fail_count": 0,
            "approximated_count": 0,
        }
    text = path.read_text(encoding="utf-8")
    fail_count = len(re.findall(r"^\[FAIL\]", text, flags=re.MULTILINE))
    warn_count = len(re.findall(r"^\[WARN\]", text, flags=re.MULTILINE))
    pass_count = len(re.findall(r"^\[PASS\]", text, flags=re.MULTILINE))
    approximated = re.search(r"(\d+) item\(s\) approximated", text)
    return {
        "status": "failed" if fail_count else ("warning" if warn_count else "present"),
        "path": _rel(path),
        "pass_count": pass_count,
        "warn_count": warn_count,
        "fail_count": fail_count,
        "approximated_count": int(approximated.group(1)) if approximated else 0,
    }


def _summarize_generated_documents(generated_dir: Path) -> dict:
    source_types: Counter[str] = Counter()
    generated_types: Counter[str] = Counter()
    generated_shapes = 0
    generated_lines = 0
    for path in generated_dir.glob("*.document.json"):
        try:
            payload = _read_json(path)
        except (OSError, json.JSONDecodeError):
            continue
        for page in payload.get("pages", []):
            items = page.get("items") or {}
            shapes = items.get("shapes") or []
            lines = items.get("lines") or []
            generated_shapes += len(shapes)
            generated_lines += len(lines)
            generated_types.update(str(shape.get("type", "unknown")) for shape in shapes)
    return {
        "generated_shapes": generated_shapes,
        "generated_lines": generated_lines,
        "source_item_types": dict(source_types),
        "generated_shape_types": dict(generated_types),
    }


def _package_entries(paths: list[str], run_dir: Path) -> list[dict]:
    entries = []
    if not paths:
        paths = [str(path) for path in sorted((run_dir / "generated-lucid").glob("*.lucid"))]
    for raw_path in paths:
        path = Path(raw_path)
        if not path.exists():
            path = run_dir / raw_path
        if path.exists():
            entries.append(
                {
                    "status": "present",
                    "path": _rel(path),
                    "bytes": path.stat().st_size,
                    "sha256": _sha256(path),
                }
            )
        else:
            entries.append({"status": "missing", "path": raw_path, "bytes": 0, "sha256": None})
    return entries


def _uploads(urls: list[str], verification_status: str) -> list[dict]:
    entries = []
    for url in urls:
        document_id = None
        match = re.search(
            r"lucid\.app/(?:lucidchart|lucidspark|documents)/([0-9a-fA-F-]{36})(?:/|$)",
            url,
        )
        if match:
            document_id = match.group(1)
        entries.append(
            {
                "status": "present",
                "url": url,
                "document_id": document_id,
                "uploaded_at": None,
                "verification_status": verification_status,
            }
        )
    return entries


def _action(
    action_id: str,
    label: str,
    href: str,
    remote_effect: str,
    *,
    enabled: bool,
    requires_confirm: bool = False,
    disabled_reason: Optional[str] = None,
) -> dict:
    return {
        "id": action_id,
        "label": label,
        "method": "POST",
        "href": href,
        "enabled": enabled,
        "remote_effect": remote_effect,
        "requires_confirm": requires_confirm,
        "disabled_reason": disabled_reason,
    }


def summarize_run(run_dir: Path) -> Optional[dict]:
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        return None
    try:
        manifest = _read_json(manifest_path)
    except (OSError, json.JSONDecodeError):
        return None
    run_id = run_dir.name
    source_dir = Path(manifest.get("source_replay_dir") or run_dir / "source-miro")
    if not source_dir.exists():
        source_dir = run_dir / "source-miro"
    generated_dir = run_dir / "generated-lucid"
    report_path = Path(manifest.get("report") or run_dir / "migration-report.txt")
    if not report_path.exists():
        report_path = run_dir / "migration-report.txt"
    verification_path = run_dir / "post-upload-verification.json"
    verification_status = _file_status(verification_path)
    packages = _package_entries([str(path) for path in manifest.get("archives") or []], run_dir)
    source_snapshot = _load_source_counts(source_dir)
    report = _parse_report(report_path)
    uploaded_urls = [str(url) for url in manifest.get("uploaded_urls") or [] if url]
    generated_summary = _summarize_generated_documents(generated_dir)
    source_status = source_snapshot["status"]
    if uploaded_urls:
        status = "uploaded"
    elif packages:
        status = "generated"
    elif source_status == "present":
        status = "source_only"
    else:
        status = "failed"
    if manifest.get("status") == "failed":
        status = "failed"
    generated_at = manifest.get("generated_at")
    created_at = generated_at or _now_iso()
    updated_at = datetime.fromtimestamp(
        manifest_path.stat().st_mtime, timezone.utc
    ).astimezone().isoformat(timespec="seconds")
    can_generate = source_status == "present"
    can_upload = bool(packages)
    can_verify = bool(uploaded_urls)
    return {
        "id": run_id,
        "status": status,
        "board": {
            "id": str(manifest.get("board_id") or ""),
            "name": str(manifest.get("board_name") or run_id),
        },
        "created_at": created_at,
        "updated_at": updated_at,
        "parent_run_id": manifest.get("parent_run_id"),
        "paths": {
            "run_dir": _rel(run_dir),
            "source_replay_dir": _rel(source_dir),
            "generated_lucid_dir": _rel(generated_dir),
            "manifest": _rel(manifest_path),
            "report": _rel(report_path),
        },
        "artifacts": {
            "source_snapshot": source_snapshot,
            "packages": packages,
            "report": report,
            "uploads": _uploads(uploaded_urls, verification_status),
            "verification": {
                "status": verification_status,
                "path": _rel(verification_path) if verification_path.exists() else None,
            },
        },
        "summary": {
            "source_items": source_snapshot["item_count"],
            "generated_shapes": generated_summary["generated_shapes"],
            "source_connectors": source_snapshot["connector_count"],
            "generated_lines": generated_summary["generated_lines"],
            "source_item_types": generated_summary["source_item_types"],
            "generated_shape_types": generated_summary["generated_shape_types"],
        },
        "actions": [
            _action(
                "generate",
                "Regenerate locally",
                f"/api/runs/{run_id}/generate",
                "none",
                enabled=can_generate,
                disabled_reason=None if can_generate else "No cached source snapshot exists.",
            ),
            _action(
                "upload",
                "Upload to Lucid",
                f"/api/runs/{run_id}/upload",
                "lucid_write",
                enabled=can_upload,
                requires_confirm=True,
                disabled_reason=None if can_upload else "No generated .lucid package exists.",
            ),
            _action(
                "verify_upload",
                "Verify upload",
                f"/api/runs/{run_id}/verify-upload",
                "lucid_read",
                enabled=can_verify,
                disabled_reason=None if can_verify else "No Lucid upload URL is recorded.",
            ),
        ],
    }


def list_runs(runs_dir: str | Path) -> list[dict]:
    base = Path(runs_dir)
    if not base.exists():
        return []
    runs = [summary for path in base.iterdir() if path.is_dir() for summary in [summarize_run(path)] if summary]
    return sorted(runs, key=lambda run: run["updated_at"], reverse=True)


def get_run(runs_dir: str | Path, run_id: str) -> Optional[dict]:
    if "/" in run_id or "\\" in run_id or run_id in {"", ".", ".."}:
        return None
    return summarize_run(Path(runs_dir) / run_id)

