"""Miro extraction orchestration."""
from __future__ import annotations

import re
from typing import Dict, List

from errors import ApiError
from miro.client import MiroClient
from miro.models import MiroBoardModel, MiroConnector, MiroItem


def _board_name(metadata: Dict) -> str:
    name = metadata.get("name") or metadata.get("title")
    if name:
        return str(name)
    data = metadata.get("data")
    if isinstance(data, dict) and data.get("name"):
        return str(data["name"])
    return "Imported Miro Board"


def _image_extension(content_type: str, fallback: str = ".png") -> str:
    normalized = content_type.split(";", 1)[0].strip().lower()
    return {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/gif": ".gif",
        "image/bmp": ".bmp",
        "image/tiff": ".tiff",
        "image/svg+xml": ".svg",
    }.get(normalized, fallback)


def _safe_asset_name(item_id: str, extension: str) -> str:
    safe_id = re.sub(r"[^A-Za-z0-9_-]+", "_", item_id).strip("_") or "image"
    return f"{safe_id}{extension}"


def _cache_image_assets(client: MiroClient, items: List[MiroItem]) -> tuple[Dict[str, bytes], List[str]]:
    assets: Dict[str, bytes] = {}
    warnings: List[str] = []
    for item in items:
        if item.type != "image":
            continue
        image_url = item.data.get("imageUrl") or item.data.get("url") or item.data.get("src")
        if not image_url:
            warnings.append(f"Image item {item.id} did not include an image URL to cache.")
            continue
        fetch_url = str(image_url).replace("redirect=false", "redirect=true")
        try:
            content, content_type = client.get_binary(fetch_url)
        except ApiError as exc:
            warnings.append(f"Image item {item.id} could not be cached locally: {exc}")
            continue
        if not content or "json" in content_type.lower():
            warnings.append(
                f"Image item {item.id} did not return image bytes when caching was attempted."
            )
            continue
        filename = _safe_asset_name(item.id, _image_extension(content_type))
        assets[filename] = content
        item.data["imageRef"] = filename
        item.raw = dict(item.raw)
        raw_data = dict(item.raw.get("data") or {})
        raw_data["imageRef"] = filename
        item.raw["data"] = raw_data
    return assets, warnings


def extract_board(client: MiroClient, board_id: str) -> MiroBoardModel:
    """Fetch a board's metadata, items, and connectors into internal models."""
    try:
        metadata = client.get_board(board_id)
    except ApiError:
        metadata = {"id": board_id, "name": board_id}

    raw_items: List[Dict] = client.get_board_items(board_id)
    raw_connectors: List[Dict] = client.get_board_connectors(board_id)
    items = [MiroItem.from_api(item, index=index) for index, item in enumerate(raw_items)]
    connectors = [
        MiroConnector.from_api(connector, index=index)
        for index, connector in enumerate(raw_connectors)
    ]
    image_assets, warnings = _cache_image_assets(client, items)
    return MiroBoardModel(
        id=str(metadata.get("id") or board_id),
        name=_board_name(metadata),
        items=items,
        connectors=connectors,
        warnings=warnings,
        raw=metadata,
        image_assets=image_assets,
    )
