"""Internal Miro data models.

The Miro REST API is permissive and changes shape across item types. These
models keep the raw payload available while normalizing the fields the
translator needs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import html
import math
import re
from typing import Any, Dict, Iterable, List, Optional


def _number(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _strip_html(value: Any) -> str:
    text = str(value or "")
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</p\s*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def _estimate_text_height(data: Dict[str, Any], style: Dict[str, Any], width: float) -> float:
    text = _strip_html(data.get("content") or data.get("text") or data.get("title") or "")
    font_size = max(_number(style.get("fontSize"), 16), 8)
    if not text:
        return font_size * 1.4
    average_char_width = font_size * 0.55
    chars_per_line = max(int(max(width, font_size * 4) / average_char_width), 1)
    line_count = 0
    for paragraph in text.splitlines() or [text]:
        line_count += max(math.ceil(len(paragraph) / chars_per_line), 1)
    return max(line_count * font_size * 1.3, font_size * 1.4)


def _default_geometry(item_type: str) -> tuple[float, float] | None:
    defaults = {
        "alignment_scale": (220.0, 80.0),
        "people": (80.0, 80.0),
        "spinner": (64.0, 64.0),
        "widgets_stack": (160.0, 80.0),
    }
    return defaults.get(item_type)


@dataclass(frozen=True)
class MiroGeometry:
    width: float = 0.0
    height: float = 0.0
    rotation: float = 0.0

    @classmethod
    def from_api(cls, payload: Optional[Dict[str, Any]]) -> "MiroGeometry":
        payload = payload or {}
        return cls(
            width=_number(payload.get("width")),
            height=_number(payload.get("height")),
            rotation=_number(payload.get("rotation")),
        )

    def to_dict(self) -> Dict[str, float]:
        return {"width": self.width, "height": self.height, "rotation": self.rotation}


@dataclass(frozen=True)
class MiroPosition:
    x: float = 0.0
    y: float = 0.0
    origin: str = "center"
    relative_to: str = "canvas_center"

    @classmethod
    def from_api(cls, payload: Optional[Dict[str, Any]]) -> "MiroPosition":
        payload = payload or {}
        return cls(
            x=_number(payload.get("x")),
            y=_number(payload.get("y")),
            origin=str(payload.get("origin") or "center"),
            relative_to=str(payload.get("relativeTo") or payload.get("relative_to") or "canvas_center"),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {"x": self.x, "y": self.y, "origin": self.origin, "relativeTo": self.relative_to}


@dataclass
class MiroItem:
    id: str
    type: str
    data: Dict[str, Any] = field(default_factory=dict)
    style: Dict[str, Any] = field(default_factory=dict)
    position: MiroPosition = field(default_factory=MiroPosition)
    geometry: MiroGeometry = field(default_factory=MiroGeometry)
    parent_id: Optional[str] = None
    z_index: int = 0
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api(cls, payload: Dict[str, Any], index: int = 0) -> "MiroItem":
        parent = payload.get("parent") or {}
        item_type = str(payload.get("type") or "unknown")
        data = dict(payload.get("data") or {})
        style = dict(payload.get("style") or {})
        geometry = MiroGeometry.from_api(payload.get("geometry"))
        if item_type == "text" and geometry.width > 0 and geometry.height <= 0:
            geometry = MiroGeometry(
                width=geometry.width,
                height=_estimate_text_height(data, style, geometry.width),
                rotation=geometry.rotation,
            )
        elif geometry.width <= 0 or geometry.height <= 0:
            default_geometry = _default_geometry(item_type)
            if default_geometry is not None:
                width = geometry.width if geometry.width > 0 else default_geometry[0]
                height = geometry.height if geometry.height > 0 else default_geometry[1]
                geometry = MiroGeometry(width=width, height=height, rotation=geometry.rotation)
        return cls(
            id=str(payload.get("id") or f"item-{index}"),
            type=item_type,
            data=data,
            style=style,
            position=MiroPosition.from_api(payload.get("position")),
            geometry=geometry,
            parent_id=str(parent.get("id")) if parent.get("id") else None,
            z_index=int(_number(payload.get("zIndex", payload.get("z_index", index)), index)),
            raw=dict(payload),
        )

    @property
    def has_geometry(self) -> bool:
        return self.geometry.width > 0 and self.geometry.height > 0

    def to_raw_dict(self) -> Dict[str, Any]:
        if self.raw:
            return dict(self.raw)
        payload: Dict[str, Any] = {
            "id": self.id,
            "type": self.type,
            "data": dict(self.data),
            "style": dict(self.style),
            "position": self.position.to_dict(),
            "geometry": self.geometry.to_dict(),
        }
        if self.parent_id:
            payload["parent"] = {"id": self.parent_id}
        return payload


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
            if isinstance(value.get("shape"), dict) and value["shape"].get("id"):
                return str(value["shape"]["id"])
    return None


@dataclass
class MiroConnector:
    id: str
    start_item_id: Optional[str] = None
    end_item_id: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)
    style: Dict[str, Any] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict)
    z_index: int = 0

    @classmethod
    def from_api(cls, payload: Dict[str, Any], index: int = 0) -> "MiroConnector":
        data = dict(payload.get("data") or {})
        start_id = _endpoint_id(payload, ("startItem", "start", "start_item", "startItemId"))
        end_id = _endpoint_id(payload, ("endItem", "end", "end_item", "endItemId"))
        if start_id is None:
            start_id = _endpoint_id(data, ("startItem", "start", "start_item", "startItemId"))
        if end_id is None:
            end_id = _endpoint_id(data, ("endItem", "end", "end_item", "endItemId"))
        return cls(
            id=str(payload.get("id") or f"connector-{index}"),
            start_item_id=start_id,
            end_item_id=end_id,
            data=data,
            style=dict(payload.get("style") or {}),
            raw=dict(payload),
            z_index=int(_number(payload.get("zIndex", payload.get("z_index", index)), index)),
        )


@dataclass
class MiroBoardModel:
    id: str
    name: str
    items: List[MiroItem] = field(default_factory=list)
    connectors: List[MiroConnector] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict)
    image_assets: Dict[str, bytes] = field(default_factory=dict)

    @property
    def visual_items(self) -> List[MiroItem]:
        return [item for item in self.items if item.has_geometry]
