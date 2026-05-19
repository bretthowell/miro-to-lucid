"""Lucid Standard Import document models."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


def _without_empty(payload: Dict[str, Any]) -> Dict[str, Any]:
    return {
        key: value
        for key, value in payload.items()
        if value not in (None, {}, []) and value != ""
    }


@dataclass
class LucidShape:
    id: str
    type: str
    boundingBox: Dict[str, float]
    text: str = ""
    style: Dict[str, Any] = field(default_factory=dict)
    stroke: Dict[str, Any] = field(default_factory=dict)
    image: Dict[str, Any] = field(default_factory=dict)
    opacity: Optional[int] = None
    note: str = ""
    zIndex: Optional[int] = None
    customData: List[Dict[str, Any]] = field(default_factory=list)
    linkedData: List[Dict[str, Any]] = field(default_factory=list)
    magnetize: Optional[bool] = None
    assistedLayout: Optional[bool] = None
    containerTitle: Dict[str, Any] = field(default_factory=dict)
    rotation: Optional[float] = None
    original_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        bounding_box = dict(self.boundingBox)
        if self.rotation is not None:
            bounding_box["rotation"] = self.rotation
        payload = _without_empty(
            {
                "id": self.id,
                "type": self.type,
                "boundingBox": bounding_box,
                "style": self.style,
                "stroke": self.stroke,
                "image": self.image,
                "opacity": self.opacity,
                "zIndex": self.zIndex,
                "customData": self.customData,
                "linkedData": self.linkedData,
                "magnetize": self.magnetize,
                "assistedLayout": self.assistedLayout,
                "containerTitle": self.containerTitle,
            }
        )
        payload["text"] = self.text
        return payload


@dataclass
class LucidLine:
    id: str
    lineType: str
    endpoint1: Dict[str, Any]
    endpoint2: Dict[str, Any]
    stroke: Dict[str, Any] = field(default_factory=dict)
    text: List[Dict[str, Any]] = field(default_factory=list)
    joints: List[Dict[str, float]] = field(default_factory=list)
    note: str = ""
    zIndex: Optional[int] = None
    customData: List[Dict[str, Any]] = field(default_factory=list)
    linkedData: List[Dict[str, Any]] = field(default_factory=list)
    original_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return _without_empty(
            {
                "id": self.id,
                "lineType": self.lineType,
                "endpoint1": self.endpoint1,
                "endpoint2": self.endpoint2,
                "stroke": self.stroke,
                "text": self.text,
                "joints": self.joints,
                "zIndex": self.zIndex,
                "customData": self.customData,
                "linkedData": self.linkedData,
            }
        )


@dataclass
class LucidGroup:
    id: str
    items: List[str] = field(default_factory=list)
    note: str = ""
    zIndex: Optional[int] = None
    customData: List[Dict[str, Any]] = field(default_factory=list)
    linkedData: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return _without_empty(
            {
                "id": self.id,
                "items": self.items,
                "zIndex": self.zIndex,
                "customData": self.customData,
                "linkedData": self.linkedData,
            }
        )


@dataclass
class LucidLayer:
    id: str
    title: str
    items: List[str] = field(default_factory=list)
    note: str = ""
    layerIndex: Optional[int] = None
    customData: List[Dict[str, Any]] = field(default_factory=list)
    linkedData: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return _without_empty(
            {
                "id": self.id,
                "title": self.title,
                "items": self.items,
                "layerIndex": self.layerIndex,
                "customData": self.customData,
                "linkedData": self.linkedData,
            }
        )


@dataclass
class LucidPage:
    id: str
    title: str
    shapes: List[LucidShape] = field(default_factory=list)
    lines: List[LucidLine] = field(default_factory=list)
    groups: List[LucidGroup] = field(default_factory=list)
    layers: List[LucidLayer] = field(default_factory=list)
    settings: Dict[str, Any] = field(default_factory=dict)
    customData: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return _without_empty(
            {
                "id": self.id,
                "title": self.title,
                "settings": self.settings,
                "shapes": [shape.to_dict() for shape in self.shapes],
                "lines": [line.to_dict() for line in self.lines],
                "groups": [group.to_dict() for group in self.groups],
                "layers": [layer.to_dict() for layer in self.layers],
                "customData": self.customData,
            }
        )


@dataclass
class LucidDocumentModel:
    pages: List[LucidPage]
    version: int = 1
    product: str = "lucidchart"
    warnings: List[str] = field(default_factory=list)
    image_files: Dict[str, bytes] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "product": self.product,
            "pages": [page.to_dict() for page in self.pages],
        }
