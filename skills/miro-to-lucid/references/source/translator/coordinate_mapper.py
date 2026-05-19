"""Coordinate conversion between Miro and Lucid."""
from __future__ import annotations

import math
from typing import Any, Dict


def _number(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(number):
        return default
    return number


def normalize_rotation(value: Any) -> float | None:
    """Normalize rotation to Lucid's finite 0-360 degree range."""
    rotation = _number(value)
    if rotation == 0:
        return None
    rotation = rotation % 360
    if rotation == 0:
        return None
    if rotation.is_integer():
        return int(rotation)
    return rotation


def translate_bounds(miro_position: Dict, miro_geometry: Dict) -> Dict[str, float]:
    """Translate Miro position/geometry to a Lucid top-left bounding box."""
    width = max(_number(miro_geometry.get("width")), 1.0)
    height = max(_number(miro_geometry.get("height")), 1.0)
    x = _number(miro_position.get("x"))
    y = _number(miro_position.get("y"))
    origin = str(miro_position.get("origin") or "center").lower()

    if origin in {"top-left", "top_left", "left-top", "left_top"}:
        top_left_x = x
        top_left_y = y
    else:
        top_left_x = x - width / 2
        top_left_y = y - height / 2

    return {"x": top_left_x, "y": top_left_y, "w": width, "h": height}
