"""Style translation helpers."""
from __future__ import annotations

import math
import re
from typing import Any, Dict, Optional


HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
LUCID_STROKE_STYLES = {"solid", "dashed", "dotted"}
MIRO_COLOR_TOKENS = {
    "black": "#1C1C1E",
    "blue": "#659DF2",
    "dark_blue": "#4262FF",
    "dark_green": "#2D9B48",
    "gray": "#9A9994",
    "green": "#2DC75C",
    "light_pink": "#F6D2D6",
    "orange": "#FAC710",
    "pink": "#DA0063",
    "purple": "#8F7FEE",
    "red": "#F24726",
    "yellow": "#FFF9B1",
}


def _valid_color(value: Optional[str], default: str) -> str:
    if not value:
        return default
    value = str(value).strip()
    token = value.lower()
    if token in MIRO_COLOR_TOKENS:
        return MIRO_COLOR_TOKENS[token]
    if value.lower() == "transparent":
        return "#FFFFFF"
    if HEX_COLOR_RE.match(value):
        if len(value) == 4:
            return ("#" + "".join(ch * 2 for ch in value[1:])).upper()
        return value.upper()
    if value.startswith("rgba(") or value.startswith("rgb("):
        numbers = re.findall(r"[\d.]+", value)
        if len(numbers) >= 3:
            parts = [max(0, min(255, int(float(number)))) for number in numbers[:3]]
            return "#" + "".join(f"{part:02X}" for part in parts)
    return default


def valid_color(value: Optional[str], default: str = "#333333") -> str:
    """Normalize an incoming color to a Lucid-friendly hex value."""
    return _valid_color(value, default)


def valid_stroke_style(value: Optional[Any], default: str = "solid") -> str:
    """Normalize incoming stroke styles to Lucid's documented enum."""
    if value is None:
        return default
    style = str(value).strip()
    if style == "normal":
        return "solid"
    if style in LUCID_STROKE_STYLES:
        return style
    return default


def valid_stroke_width(value: Optional[Any], default: int = 1) -> int:
    """Normalize incoming stroke widths to positive Lucid integer values."""
    if value is None:
        return default
    try:
        width = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(width) or width <= 0:
        return default
    return max(int(width), 1)


def translate_colors(miro_fill: str, miro_stroke: str) -> dict:
    """Translate Miro fill/stroke colors into Lucid style fragments."""
    return {
        "fill": {"type": "color", "color": _valid_color(miro_fill, "#FFFFFF")},
        "stroke": {
            "color": _valid_color(miro_stroke, "#333333"),
            "width": 1,
            "style": "solid",
        },
    }


def translate_text_style(miro_style: Dict[str, Any]) -> dict:
    """Map common Miro text style keys to Lucid-style keys."""
    style: Dict[str, Any] = {}
    if miro_style.get("fontFamily"):
        style["fontFamily"] = str(miro_style["fontFamily"])
    if miro_style.get("fontSize"):
        style["fontSize"] = miro_style["fontSize"]
    if miro_style.get("textAlign"):
        style["align"] = miro_style["textAlign"]
    if miro_style.get("color"):
        style["color"] = _valid_color(str(miro_style["color"]), "#1F2933")
    if miro_style.get("bold") is not None:
        style["bold"] = bool(miro_style["bold"])
    if miro_style.get("italic") is not None:
        style["italic"] = bool(miro_style["italic"])
    return style


def translate_item_style(miro_style: Dict[str, Any]) -> Dict[str, Any]:
    fill = miro_style.get("fillColor") or miro_style.get("backgroundColor") or "#FFFFFF"
    stroke = miro_style.get("borderColor") or miro_style.get("strokeColor") or "#333333"
    lucid_style = translate_colors(str(fill), str(stroke))
    if miro_style.get("borderStyle"):
        lucid_style["stroke"]["style"] = valid_stroke_style(miro_style["borderStyle"])
    if miro_style.get("borderWidth"):
        lucid_style["stroke"]["width"] = valid_stroke_width(miro_style["borderWidth"])
    text_style = translate_text_style(miro_style)
    if text_style.get("color"):
        lucid_style["textColor"] = text_style["color"]
    return lucid_style
