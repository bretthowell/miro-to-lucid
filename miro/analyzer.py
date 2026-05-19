"""
Analyzer module for evaluating Miro datasets prior to translation.
"""
from __future__ import annotations

import json
import math
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from config import LUCID_MAX_CHUNKS
from errors import ChunkingError


Bounds = Tuple[float, float, float, float]


def _number(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _bounds(item: Dict[str, Any]) -> Optional[Bounds]:
    geometry = item.get("geometry") or {}
    position = item.get("position") or {}
    width = _number(geometry.get("width"))
    height = _number(geometry.get("height"))
    if width <= 0 or height <= 0:
        return None
    x = _number(position.get("x"))
    y = _number(position.get("y"))
    origin = str(position.get("origin") or "center").lower()
    if origin in {"top-left", "top_left", "left-top", "left_top"}:
        left = x
        top = y
    else:
        left = x - width / 2
        top = y - height / 2
    return left, top, left + width, top + height


def _overlaps(a: Bounds, b: Bounds, proximity: float = 0.0) -> bool:
    return not (
        a[2] + proximity < b[0]
        or b[2] + proximity < a[0]
        or a[3] + proximity < b[1]
        or b[3] + proximity < a[1]
    )


def _contains(outer: Bounds, inner: Bounds, tolerance: float = 1.0) -> bool:
    return (
        outer[0] - tolerance <= inner[0]
        and outer[1] - tolerance <= inner[1]
        and outer[2] + tolerance >= inner[2]
        and outer[3] + tolerance >= inner[3]
    )


def _center(bounds: Bounds) -> Tuple[float, float]:
    return (bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2


def _distance(a: Bounds, b: Bounds) -> float:
    ax, ay = _center(a)
    bx, by = _center(b)
    return math.hypot(ax - bx, ay - by)


def _endpoint_id(payload: Dict[str, Any], names: Iterable[str]) -> Optional[str]:
    for name in names:
        value = payload.get(name)
        if isinstance(value, str):
            return value
        if isinstance(value, dict):
            if value.get("id"):
                return str(value["id"])
            if isinstance(value.get("item"), dict) and value["item"].get("id"):
                return str(value["item"]["id"])
    return None


def _connector_endpoints(item: Dict[str, Any]) -> Tuple[Optional[str], Optional[str]]:
    data = item.get("data") if isinstance(item.get("data"), dict) else {}
    start = _endpoint_id(item, ("startItem", "start", "startItemId"))
    end = _endpoint_id(item, ("endItem", "end", "endItemId"))
    if start is None:
        start = _endpoint_id(data, ("startItem", "start", "startItemId"))
    if end is None:
        end = _endpoint_id(data, ("endItem", "end", "endItemId"))
    return start, end


def _visual_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [item for item in items if item.get("type") != "connector" and _bounds(item)]


def _enclosing_frames(items: List[Dict[str, Any]]) -> Set[str]:
    visual = [item for item in _visual_items(items) if item.get("type") != "frame"]
    frames = [item for item in _visual_items(items) if item.get("type") == "frame"]
    enclosing: Set[str] = set()
    if not visual:
        return enclosing
    for frame in frames:
        frame_bounds = _bounds(frame)
        if frame_bounds and all(_contains(frame_bounds, _bounds(item)) for item in visual if _bounds(item)):
            enclosing.add(str(frame.get("id")))
    return enclosing


def _components(items: List[Dict[str, Any]], proximity: float = 80.0) -> List[List[str]]:
    visual = _visual_items(items)
    enclosing = _enclosing_frames(items)
    candidates = [item for item in visual if str(item.get("id")) not in enclosing]
    bounds_by_id = {str(item.get("id")): _bounds(item) for item in candidates}
    ids = [item_id for item_id, bounds in bounds_by_id.items() if bounds is not None]
    adjacency: Dict[str, Set[str]] = {item_id: set() for item_id in ids}

    for index, left_id in enumerate(ids):
        left_bounds = bounds_by_id[left_id]
        if left_bounds is None:
            continue
        for right_id in ids[index + 1 :]:
            right_bounds = bounds_by_id[right_id]
            if right_bounds is None:
                continue
            close = _overlaps(left_bounds, right_bounds) or _distance(left_bounds, right_bounds) <= proximity
            if close:
                adjacency[left_id].add(right_id)
                adjacency[right_id].add(left_id)

    components: List[List[str]] = []
    seen: Set[str] = set()
    for item_id in ids:
        if item_id in seen:
            continue
        stack = [item_id]
        seen.add(item_id)
        component: List[str] = []
        while stack:
            current = stack.pop()
            component.append(current)
            for neighbor in adjacency[current]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    stack.append(neighbor)
        components.append(sorted(component))
    return components

def estimate_json_size(items: List[Dict]) -> int:
    """
    Calculates an estimated byte size of the resulting Lucid JSON payload
    based on the incoming Miro items.
    
    Returns the estimated size in bytes.
    """
    raw_size = len(json.dumps(items, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    return int(raw_size * 1.35) + 512

def can_spatially_chunk(items: List[Dict], max_chunks: int = LUCID_MAX_CHUNKS) -> bool:
    """
    Analyzes the geometric coordinates of all items to determine if the board
    can be logically divided into distinct, non-overlapping spatial clusters.
    Returns False if everything is heavily nested (e.g., inside one parent frame).
    """
    components = _components(items)
    return 1 < len(components) <= max_chunks

def perform_spatial_chunking(
    items: List[Dict],
    max_chunks: int = LUCID_MAX_CHUNKS,
) -> List[List[Dict]]:
    """
    Divides the original list of items into multiple lists, where each list
    represents a spatial cluster that safely fits under the 1.5MB limit.
    """
    components = _components(items)
    if len(components) <= 1:
        raise ChunkingError("The board layout does not contain separable spatial clusters.")
    if len(components) > max_chunks:
        raise ChunkingError(
            f"The board requires {len(components)} chunks, exceeding the limit of {max_chunks}."
        )

    items_by_id = {str(item.get("id")): item for item in items if item.get("id") is not None}
    enclosing_frames = [items_by_id[item_id] for item_id in _enclosing_frames(items) if item_id in items_by_id]
    chunks: List[List[Dict]] = []
    for component in components:
        component_ids = set(component)
        chunk = list(enclosing_frames)
        for item_id in component:
            if item_id in items_by_id:
                chunk.append(items_by_id[item_id])
        for item in items:
            if item.get("type") != "connector":
                continue
            start, end = _connector_endpoints(item)
            if start in component_ids and end in component_ids:
                chunk.append(item)
        chunks.append(chunk)
    return chunks
