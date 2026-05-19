"""
Maps Miro shape types to standard Lucid shapes.
"""
from __future__ import annotations

import html
import re
from typing import Dict, Any

from lucid.models import LucidShape
from miro.models import MiroItem
from translator.coordinate_mapper import normalize_rotation, translate_bounds
from translator.style_mapper import translate_item_style


PLACEHOLDER_TEXT = "[Unsupported Miro Element: Manual Migration Required]"
PLACEHOLDER_STYLE = {
    "fill": {"type": "color", "color": "#FFF1F2"},
    "stroke": {"color": "#DC2626", "style": "dashed", "width": 2},
    "textColor": "#7F1D1D",
}

# Keep these values synced with docs/APIs/lucid-standard-import-reference.md.
MIRO_SHAPE_TO_LUCID = {
    "rectangle": "rectangle",
    "round_rectangle": "terminator",
    "rounded_rectangle": "terminator",
    "circle": "circle",
    "ellipse": "circle",
    "diamond": "diamond",
    "rhombus": "diamond",
    "triangle": "isoscelesTriangle",
    "parallelogram": "data",
    "trapezoid": "manualOperation",
    "can": "database",
    "cloud": "cloud",
    "cross": "cross",
    "flow_chart_connector": "connector",
    "flow_chart_decision": "decision",
    "flow_chart_delay": "delay",
    "flow_chart_display": "display",
    "flow_chart_document": "document",
    "flow_chart_input_output": "data",
    "flow_chart_internal_storage": "internalStorage",
    "flow_chart_manual_input": "manualInput",
    "flow_chart_manual_operation": "manualOperation",
    "flow_chart_merge": "merge",
    "flow_chart_multidocument": "multipleDocuments",
    "flow_chart_note_square": "note",
    "flow_chart_offpage_connector": "offPageLink",
    "flow_chart_preparation": "preparation",
    "flow_chart_process": "process",
    "flow_chart_terminator": "terminator",
}


def _strip_html(value: Any) -> str:
    text = str(value or "")
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</p\s*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def _rich_text(value: Any) -> str:
    """Return Lucid-compatible rich text when Miro provides HTML."""
    text = str(value or "").strip()
    return "" if text and not _strip_html(text) else text


def _miro_note(miro_item: MiroItem, reason: str) -> str:
    return f"Miro item {miro_item.id} ({miro_item.type}) was migrated with an approximation: {reason}"


def _custom_data(miro_item: MiroItem, **extra: Any) -> list[dict[str, str]]:
    values = {
        "miro_id": miro_item.id,
        "miro_type": miro_item.type,
    }
    for key, value in extra.items():
        if value not in (None, ""):
            values[key] = str(value)
    return [{"key": key, "value": value} for key, value in values.items()]


def _external_image_url(value: Any) -> str:
    return str(value).replace("redirect=false", "redirect=true")


def stable_lucid_id(prefix: str, original_id: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", str(original_id)).strip("_")
    if not safe:
        safe = "item"
    return f"{prefix}_{safe}"


def map_type(miro_type: str, miro_style: Dict) -> str:
    """
    Determines the closest Lucid shape equivalent.
    """
    if miro_type == "sticky_note":
        return "stickyNote"
    if miro_type == "text":
        return "text"
    if miro_type == "frame":
        return "rectangleContainer"
    if miro_type == "shape":
        shape = str((miro_style or {}).get("shape") or "").lower()
        return MIRO_SHAPE_TO_LUCID.get(shape, "process")
    return "process"


def _unsupported_approximation(
    miro_item: MiroItem,
    style: Dict[str, Any],
    data: Dict[str, Any],
) -> Dict[str, Any]:
    base_style = translate_item_style(style)
    if miro_item.type == "card":
        theme = style.get("cardTheme") or "#FFFFFF"
        card_style = translate_item_style({"fillColor": theme, "borderColor": theme})
        card_style["textColor"] = "#1A1A1A"
        assignee = data.get("assigneeId")
        title = _rich_text(data.get("title") or "")
        return {
            "type": "rectangle",
            "text": title,
            "style": card_style,
            "note": _miro_note(miro_item, "Miro card metadata was preserved as custom data."),
            "customData": _custom_data(miro_item, assigneeId=assignee),
        }
    if miro_item.type == "image":
        image_ref = data.get("imageRef") or data.get("ref")
        image_url = data.get("imageUrl") or data.get("url") or data.get("src")
        if image_ref:
            return {
                "type": "image",
                "text": "",
                "style": {},
                "stroke": {"color": "#9CA3AF", "style": "solid", "width": 1},
                "image": {"type": "image", "ref": str(image_ref), "imageScale": "fit"},
                "note": _miro_note(miro_item, "Miro image bytes were embedded in the Lucid archive."),
                "customData": _custom_data(miro_item, imageRef=image_ref),
            }
        if image_url:
            normalized_url = _external_image_url(image_url)
            return {
                "type": "image",
                "text": "",
                "style": {},
                "stroke": {"color": "#9CA3AF", "style": "solid", "width": 1},
                "image": {"type": "image", "url": normalized_url, "imageScale": "fit"},
                "note": _miro_note(
                    miro_item,
                    "Miro image URL was referenced directly; private Miro URLs may require future asset caching.",
                ),
                "customData": _custom_data(miro_item, imageUrl=normalized_url),
            }
        return {
            "type": "rectangle",
            "text": "",
            "style": {
                "fill": {"type": "color", "color": "#F3F4F6"},
                "stroke": {"color": "#9CA3AF", "style": "dashed", "width": 1},
            },
            "note": _miro_note(miro_item, "No image URL or embedded image bytes were available."),
            "customData": _custom_data(miro_item),
        }
    if miro_item.type == "kanban":
        return {
            "type": "rectangleContainer",
            "text": "",
            "style": {
                "fill": {"type": "color", "color": "#F8FAFC"},
                "stroke": {"color": "#64748B", "style": "dashed", "width": 2},
            },
            "magnetize": True,
            "assistedLayout": False,
            "note": _miro_note(miro_item, "Miro kanban lanes/native behavior were approximated."),
            "customData": _custom_data(miro_item),
        }
    if miro_item.type == "doc_format":
        text = _rich_text(data.get("html") or data.get("content") or "")
        return {
            "type": "rectangle",
            "text": text,
            "style": {
                "fill": {"type": "color", "color": "#FFFFFF"},
                "stroke": {"color": "#CBD5E1", "style": "solid", "width": 1},
                "textColor": "#334155",
            },
            "note": _miro_note(miro_item, "Miro doc behavior was flattened into a Lucid shape."),
            "customData": _custom_data(miro_item, contentType=data.get("contentType")),
        }
    if miro_item.type == "stamp":
        return {
            "type": "circle",
            "text": "",
            "style": {
                "fill": {"type": "color", "color": "#FEF3C7"},
                "stroke": {"color": "#F59E0B", "style": "solid", "width": 2},
            },
            "note": _miro_note(miro_item, "Miro stamp icon was approximated."),
            "customData": _custom_data(miro_item),
        }
    if miro_item.type == "widgets_stack":
        return {
            "type": "rectangle",
            "text": "",
            "style": {
                "fill": {"type": "color", "color": "#EEF2FF"},
                "stroke": {"color": "#6366F1", "style": "dashed", "width": 1},
            },
            "note": _miro_note(miro_item, "Miro widget stack internals were not exposed by the replay payload."),
            "customData": _custom_data(miro_item),
        }
    if miro_item.type == "spinner":
        return {
            "type": "circle",
            "text": "",
            "style": {
                "fill": {"type": "color", "color": "#E0F2FE"},
                "stroke": {"color": "#0284C7", "style": "solid", "width": 2},
            },
            "note": _miro_note(miro_item, "Miro spinner behavior was approximated."),
            "customData": _custom_data(miro_item),
        }
    if miro_item.type == "alignment_scale":
        return {
            "type": "rectangle",
            "text": "",
            "style": {
                "fill": {"type": "color", "color": "#ECFDF5"},
                "stroke": {"color": "#10B981", "style": "solid", "width": 1},
            },
            "note": _miro_note(miro_item, "Miro alignment scale behavior was approximated."),
            "customData": _custom_data(miro_item),
        }
    if miro_item.type == "people":
        return {
            "type": "circle",
            "text": "",
            "style": {
                "fill": {"type": "color", "color": "#FCE7F3"},
                "stroke": {"color": "#DB2777", "style": "solid", "width": 1},
            },
            "note": _miro_note(miro_item, "Miro people widget names/avatars were not exposed by the replay payload."),
            "customData": _custom_data(miro_item),
        }
    if miro_item.type == "unknown":
        return {
            "type": "rectangle",
            "text": "",
            "style": {
                "fill": {"type": "color", "color": "#F8FAFC"},
                "stroke": {"color": "#94A3B8", "style": "dashed", "width": 1},
            },
            "note": _miro_note(miro_item, "Miro returned this item without a supported type."),
            "customData": _custom_data(miro_item),
        }
    return {
        "type": "rectangle",
        "text": PLACEHOLDER_TEXT,
        "style": dict(PLACEHOLDER_STYLE),
        "note": _miro_note(miro_item, "No source-specific approximation is implemented."),
        "customData": _custom_data(miro_item),
    }


def translate_shape(miro_item: Any) -> Any:
    """
    Translates content, structure, and type.
    
    FALLBACK BEHAVIOR:
    If `miro_item.type` is 'unsupported_item', this function returns a 
    standard Lucid rectangle styled distinctly (e.g., dashed border) with 
    placeholder text to notify the user of the lost fidelity, preserving 
    spatial location.
    """
    if not isinstance(miro_item, MiroItem):
        miro_item = MiroItem.from_api(miro_item)

    bounds = translate_bounds(miro_item.position.to_dict(), miro_item.geometry.to_dict())
    lucid_id = stable_lucid_id("shape", miro_item.id)
    data = miro_item.data or {}
    style = dict(miro_item.style or {})
    if "shape" not in style and data.get("shape"):
        style["shape"] = data.get("shape")

    supported_types = {"shape", "sticky_note", "text", "frame"}
    if miro_item.type not in supported_types:
        approximation = _unsupported_approximation(miro_item, style, data)
        return LucidShape(
            id=lucid_id,
            type=approximation["type"],
            boundingBox=bounds,
            text=approximation.get("text", ""),
            style=approximation.get("style", {}),
            stroke=approximation.get("stroke", {}),
            image=approximation.get("image", {}),
            note=approximation.get("note", ""),
            zIndex=miro_item.z_index,
            customData=approximation.get("customData", []),
            magnetize=approximation.get("magnetize"),
            assistedLayout=approximation.get("assistedLayout"),
            rotation=normalize_rotation(miro_item.geometry.rotation),
            original_id=miro_item.id,
        )

    text = _rich_text(data.get("content") or data.get("text") or data.get("title") or "")
    if miro_item.type == "frame" and not text:
        text = _rich_text(data.get("name") or "")
    lucid_type = map_type(miro_item.type, style)
    lucid_style = translate_item_style(style)
    if lucid_type == "text":
        lucid_style = {}
    rotation = normalize_rotation(miro_item.geometry.rotation)
    if lucid_type.endswith("Container") and rotation is not None:
        lucid_type = "rectangle"
    return LucidShape(
        id=lucid_id,
        type=lucid_type,
        boundingBox=bounds,
        text=text,
        style=lucid_style,
        zIndex=miro_item.z_index,
        customData=_custom_data(miro_item),
        magnetize=True if lucid_type.endswith("Container") else None,
        assistedLayout=False if lucid_type.endswith("Container") else None,
        rotation=rotation if not lucid_type.endswith("Container") else None,
        original_id=miro_item.id,
    )
