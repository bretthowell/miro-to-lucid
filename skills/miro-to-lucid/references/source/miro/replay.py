"""Load saved Miro API payloads from disk for local replay."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from errors import MigrationError
from miro.extractor import _board_name
from miro.models import MiroBoardModel, MiroConnector, MiroItem


def _first_existing(directory: Path, names: Iterable[str]) -> Optional[Path]:
    for name in names:
        path = directory / name
        if path.exists():
            return path
    return None


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise MigrationError(f"Could not read replay file {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise MigrationError(f"Replay file {path} is not valid JSON: {exc}") from exc


def _extract_records(payload: Any, field_name: str) -> List[Dict[str, Any]]:
    if isinstance(payload, list):
        if all(isinstance(page, dict) and isinstance(page.get("data"), list) for page in payload):
            records: List[Dict[str, Any]] = []
            for page in payload:
                records.extend(page["data"])
            return records
        if all(isinstance(record, dict) for record in payload):
            return list(payload)
    if isinstance(payload, dict):
        value = payload.get(field_name)
        if isinstance(value, list) and all(isinstance(record, dict) for record in value):
            return list(value)
        data = payload.get("data")
        if isinstance(data, list) and all(isinstance(record, dict) for record in data):
            return list(data)
    raise MigrationError(
        "Replay payload must be a list of records, a list of API pages, "
        f"or an object containing a `{field_name}` or `data` list."
    )


def load_replay_board(replay_dir: str, board_id: Optional[str] = None) -> MiroBoardModel:
    """Load a Miro board from saved JSON files.

    Supported files:
    - `board.json` or `metadata.json` for board metadata, optional.
    - `items.json` or `board_items.json` for board items, required.
    - `connectors.json` or `board_connectors.json` for connectors, optional.
    """
    directory = Path(replay_dir)
    if not directory.is_dir():
        raise MigrationError(f"Miro replay path is not a directory: {directory}")

    board_path = _first_existing(directory, ("board.json", "metadata.json"))
    items_path = _first_existing(directory, ("items.json", "board_items.json"))
    connectors_path = _first_existing(directory, ("connectors.json", "board_connectors.json"))
    if items_path is None:
        raise MigrationError(
            f"Miro replay directory {directory} must contain items.json or board_items.json."
        )

    metadata = _read_json(board_path) if board_path is not None else {}
    if not isinstance(metadata, dict):
        raise MigrationError("Replay board metadata must be a JSON object.")
    resolved_id = str(metadata.get("id") or board_id or "replay-board")
    if board_id and resolved_id != board_id:
        metadata = dict(metadata)
        metadata["id"] = board_id
        resolved_id = board_id
    if not metadata.get("name") and not metadata.get("title"):
        metadata = dict(metadata)
        metadata["name"] = board_id or "Replay Board"

    raw_items = _extract_records(_read_json(items_path), "items")
    raw_connectors = (
        _extract_records(_read_json(connectors_path), "connectors")
        if connectors_path is not None
        else []
    )
    image_assets = {}
    images_dir = directory / "images"
    if images_dir.is_dir():
        for image_path in images_dir.iterdir():
            if image_path.is_file():
                image_assets[image_path.name] = image_path.read_bytes()

    return MiroBoardModel(
        id=resolved_id,
        name=_board_name(metadata),
        items=[MiroItem.from_api(item, index=index) for index, item in enumerate(raw_items)],
        connectors=[
            MiroConnector.from_api(connector, index=index)
            for index, connector in enumerate(raw_connectors)
        ],
        raw=metadata,
        image_assets=image_assets,
    )
