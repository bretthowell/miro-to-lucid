"""Local guardrails for Lucid Standard Import payloads."""
from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Set

from errors import TranslationError


DOCUMENT_FIELDS = {"version", "product", "pages"}
PAGE_FIELDS = {"id", "title", "settings", "shapes", "lines", "groups", "layers", "customData"}
PAGE_SETTINGS_FIELDS = {"fillColor", "infiniteCanvas", "autoTiling", "size"}
PAGE_SIZE_FIELDS = {"type", "format", "w", "h"}
SHAPE_FIELDS = {
    "id",
    "type",
    "boundingBox",
    "text",
    "style",
    "stroke",
    "image",
    "opacity",
    "zIndex",
    "customData",
    "linkedData",
    "magnetize",
    "assistedLayout",
    "containerTitle",
}
BOUNDING_BOX_FIELDS = {"x", "y", "w", "h", "rotation"}
STYLE_FIELDS = {"fill", "stroke", "rounding", "textColor"}
FILL_FIELDS = {"type", "color", "ref", "url", "imageScale"}
STROKE_FIELDS = {"color", "width", "style"}
IMAGE_FIELDS = {"type", "ref", "url", "imageScale"}
LINE_FIELDS = {
    "id",
    "lineType",
    "endpoint1",
    "endpoint2",
    "stroke",
    "text",
    "joints",
    "zIndex",
    "customData",
    "linkedData",
}
LINE_TEXT_FIELDS = {"text", "position", "side"}
ENDPOINT_FIELDS = {"type", "style", "shapeId", "lineId", "position"}
POSITION_FIELDS = {"x", "y"}
GROUP_FIELDS = {"id", "items", "zIndex", "customData", "linkedData"}
LAYER_FIELDS = {"id", "title", "items", "layerIndex", "customData", "linkedData"}

SHAPE_TYPES = {
    "braceContainer",
    "bracketContainer",
    "circleContainer",
    "circle",
    "cloud",
    "cross",
    "data",
    "decision",
    "diamond",
    "doubleArrow",
    "delay",
    "display",
    "document",
    "database",
    "hotspot",
    "image",
    "internalStorage",
    "isoscelesTriangle",
    "connector",
    "manualInput",
    "manualOperation",
    "merge",
    "multipleDocuments",
    "note",
    "offPageLink",
    "process",
    "preparation",
    "rectangle",
    "rectangleContainer",
    "roundedRectangleContainer",
    "sparkCalloutSquare",
    "sparkContainer",
    "stickyNote",
    "terminator",
    "text",
}
STROKE_STYLES = {"solid", "dashed", "dotted"}
LINE_TYPES = {"straight", "elbow", "curved"}
ENDPOINT_TYPES = {"shapeEndpoint", "lineEndpoint", "positionEndpoint"}
ENDPOINT_STYLES = {
    "none",
    "aggregation",
    "arrow",
    "hollowArrow",
    "openArrow",
    "async1",
    "async2",
    "closedSquare",
    "openSquare",
    "bpmnConditional",
    "bpmnDefault",
    "closedCircle",
    "openCircle",
    "composition",
    "exactlyOne",
    "generalization",
    "many",
    "nesting",
    "one",
    "oneOrMore",
    "zeroOrMore",
    "zeroOrOne",
}
FILL_TYPES = {"color", "image"}
IMAGE_SCALES = {"fit", "fill", "stretch", "original", "tile"}
LINE_SIDES = {"top", "middle", "bottom"}


def validate_document_payload(payload: Dict[str, Any]) -> None:
    """Raise a local error for payloads likely to be rejected by Lucid."""
    errors: List[str] = []
    _validate_object(payload, DOCUMENT_FIELDS, "document", errors)
    if payload.get("product") != "lucidchart":
        errors.append("document.product must be 'lucidchart'")
    pages = payload.get("pages")
    if not isinstance(pages, list) or not pages:
        errors.append("document.pages must be a non-empty list")
        pages = []

    used_ids: Set[str] = set()
    for page_index, page in enumerate(pages):
        _validate_page(page, f"pages[{page_index}]", used_ids, errors)

    if errors:
        preview = "; ".join(errors[:10])
        suffix = f"; and {len(errors) - 10} more" if len(errors) > 10 else ""
        raise TranslationError(f"Lucid document failed local validation: {preview}{suffix}")


def _validate_page(
    page: Any,
    path: str,
    used_ids: Set[str],
    errors: List[str],
) -> None:
    if not isinstance(page, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(page, PAGE_FIELDS, path, errors)
    shapes = page.get("shapes", [])
    lines = page.get("lines", [])
    groups = page.get("groups", [])
    layers = page.get("layers", [])
    if "settings" in page:
        _validate_page_settings(page["settings"], f"{path}.settings", errors)
    if not isinstance(shapes, list):
        errors.append(f"{path}.shapes must be a list")
        shapes = []
    if not isinstance(lines, list):
        errors.append(f"{path}.lines must be a list")
        lines = []
    if not isinstance(groups, list):
        errors.append(f"{path}.groups must be a list")
        groups = []
    if not isinstance(layers, list):
        errors.append(f"{path}.layers must be a list")
        layers = []

    page_shape_ids: Set[str] = set()
    page_item_ids: Set[str] = set()
    for shape_index, shape in enumerate(shapes):
        _validate_shape(shape, f"{path}.shapes[{shape_index}]", used_ids, page_shape_ids, errors)
        if isinstance(shape, dict) and isinstance(shape.get("id"), str):
            page_item_ids.add(shape["id"])

    for line_index, line in enumerate(lines):
        _validate_line(line, f"{path}.lines[{line_index}]", used_ids, page_shape_ids, errors)
        if isinstance(line, dict) and isinstance(line.get("id"), str):
            page_item_ids.add(line["id"])

    for group_index, group in enumerate(groups):
        _validate_group(group, f"{path}.groups[{group_index}]", used_ids, page_item_ids, errors)
        if isinstance(group, dict) and isinstance(group.get("id"), str):
            page_item_ids.add(group["id"])

    for layer_index, layer in enumerate(layers):
        _validate_layer(layer, f"{path}.layers[{layer_index}]", used_ids, page_item_ids, errors)


def _validate_shape(
    shape: Any,
    path: str,
    used_ids: Set[str],
    page_shape_ids: Set[str],
    errors: List[str],
) -> None:
    if not isinstance(shape, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(shape, SHAPE_FIELDS, path, errors)
    shape_id = _validate_id(shape.get("id"), f"{path}.id", used_ids, errors)
    if shape_id:
        page_shape_ids.add(shape_id)
    _validate_enum(shape.get("type"), SHAPE_TYPES, f"{path}.type", errors)
    _validate_bounding_box(shape.get("boundingBox"), f"{path}.boundingBox", errors)
    if "style" in shape:
        _validate_style(shape["style"], f"{path}.style", errors)
    if "stroke" in shape:
        _validate_stroke(shape["stroke"], f"{path}.stroke", errors)
    if "image" in shape:
        _validate_image(shape["image"], f"{path}.image", errors)
    if "opacity" in shape:
        _validate_opacity(shape["opacity"], f"{path}.opacity", errors)
    if "zIndex" in shape:
        _validate_integer(shape["zIndex"], f"{path}.zIndex", errors, positive=False)
    if "customData" in shape:
        _validate_data_array(shape["customData"], f"{path}.customData", errors)
    if "linkedData" in shape:
        _validate_data_array(shape["linkedData"], f"{path}.linkedData", errors)


def _validate_line(
    line: Any,
    path: str,
    used_ids: Set[str],
    page_shape_ids: Set[str],
    errors: List[str],
) -> None:
    if not isinstance(line, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(line, LINE_FIELDS, path, errors)
    _validate_id(line.get("id"), f"{path}.id", used_ids, errors)
    _validate_enum(line.get("lineType"), LINE_TYPES, f"{path}.lineType", errors)
    _validate_endpoint(line.get("endpoint1"), f"{path}.endpoint1", page_shape_ids, errors)
    _validate_endpoint(line.get("endpoint2"), f"{path}.endpoint2", page_shape_ids, errors)
    if "stroke" in line:
        _validate_stroke(line["stroke"], f"{path}.stroke", errors)
    if "text" in line:
        _validate_line_text(line["text"], f"{path}.text", errors)
    if "joints" in line:
        _validate_joints(line["joints"], f"{path}.joints", errors)
    if "zIndex" in line:
        _validate_integer(line["zIndex"], f"{path}.zIndex", errors, positive=False)
    if "customData" in line:
        _validate_data_array(line["customData"], f"{path}.customData", errors)
    if "linkedData" in line:
        _validate_data_array(line["linkedData"], f"{path}.linkedData", errors)


def _validate_endpoint(
    endpoint: Any,
    path: str,
    page_shape_ids: Set[str],
    errors: List[str],
) -> None:
    if not isinstance(endpoint, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(endpoint, ENDPOINT_FIELDS, path, errors)
    endpoint_type = endpoint.get("type")
    _validate_enum(endpoint_type, ENDPOINT_TYPES, f"{path}.type", errors)
    _validate_enum(endpoint.get("style"), ENDPOINT_STYLES, f"{path}.style", errors)
    if endpoint_type == "shapeEndpoint":
        shape_id = endpoint.get("shapeId")
        if shape_id not in page_shape_ids:
            errors.append(f"{path}.shapeId must reference a shape on the same page")
        if "position" in endpoint:
            position = endpoint.get("position")
            if not isinstance(position, dict):
                errors.append(f"{path}.position must be an object")
                return
            _validate_object(position, POSITION_FIELDS, f"{path}.position", errors)
            _validate_number(position.get("x"), f"{path}.position.x", errors)
            _validate_number(position.get("y"), f"{path}.position.y", errors)
    elif endpoint_type == "lineEndpoint":
        if not isinstance(endpoint.get("lineId"), str) or not endpoint.get("lineId"):
            errors.append(f"{path}.lineId must be a non-empty string")
        _validate_unit_number(endpoint.get("position"), f"{path}.position", errors)
    elif endpoint_type == "positionEndpoint":
        position = endpoint.get("position")
        if not isinstance(position, dict):
            errors.append(f"{path}.position must be an object")
            return
        _validate_object(position, POSITION_FIELDS, f"{path}.position", errors)
        _validate_number(position.get("x"), f"{path}.position.x", errors)
        _validate_number(position.get("y"), f"{path}.position.y", errors)


def _validate_bounding_box(bounding_box: Any, path: str, errors: List[str]) -> None:
    if not isinstance(bounding_box, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(bounding_box, BOUNDING_BOX_FIELDS, path, errors)
    for key in ("x", "y", "w", "h"):
        _validate_number(bounding_box.get(key), f"{path}.{key}", errors)
    if _is_number(bounding_box.get("w")) and bounding_box["w"] <= 0:
        errors.append(f"{path}.w must be positive")
    if _is_number(bounding_box.get("h")) and bounding_box["h"] <= 0:
        errors.append(f"{path}.h must be positive")
    if "rotation" in bounding_box:
        rotation = bounding_box["rotation"]
        _validate_number(rotation, f"{path}.rotation", errors)
        if _is_number(rotation) and not 0 <= rotation <= 360:
            errors.append(f"{path}.rotation must be between 0 and 360")


def _validate_style(style: Any, path: str, errors: List[str]) -> None:
    if not isinstance(style, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(style, STYLE_FIELDS, path, errors)
    if "fill" in style:
        fill = style["fill"]
        if not isinstance(fill, dict):
            errors.append(f"{path}.fill must be an object")
        else:
            _validate_object(fill, FILL_FIELDS, f"{path}.fill", errors)
            fill_type = fill.get("type")
            _validate_enum(fill_type, FILL_TYPES, f"{path}.fill.type", errors)
            if fill_type == "image":
                _validate_image(fill, f"{path}.fill", errors)
    if "stroke" in style:
        _validate_stroke(style["stroke"], f"{path}.stroke", errors)


def _validate_stroke(stroke: Any, path: str, errors: List[str]) -> None:
    if not isinstance(stroke, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(stroke, STROKE_FIELDS, path, errors)
    _validate_integer(stroke.get("width"), f"{path}.width", errors)
    _validate_enum(stroke.get("style"), STROKE_STYLES, f"{path}.style", errors)


def _validate_image(image: Any, path: str, errors: List[str]) -> None:
    if not isinstance(image, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(image, IMAGE_FIELDS, path, errors)
    if image.get("type") != "image":
        errors.append(f"{path}.type must be 'image'")
    if not image.get("ref") and not image.get("url"):
        errors.append(f"{path} must include ref or url")
    if "imageScale" in image:
        _validate_enum(image.get("imageScale"), IMAGE_SCALES, f"{path}.imageScale", errors)


def _validate_line_text(text_items: Any, path: str, errors: List[str]) -> None:
    if not isinstance(text_items, list):
        errors.append(f"{path} must be a list")
        return
    for index, item in enumerate(text_items):
        item_path = f"{path}[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{item_path} must be an object")
            continue
        _validate_object(item, LINE_TEXT_FIELDS, item_path, errors)
        if not isinstance(item.get("text"), str):
            errors.append(f"{item_path}.text must be a string")
        _validate_unit_number(item.get("position"), f"{item_path}.position", errors)
        _validate_enum(item.get("side"), LINE_SIDES, f"{item_path}.side", errors)


def _validate_joints(joints: Any, path: str, errors: List[str]) -> None:
    if not isinstance(joints, list):
        errors.append(f"{path} must be a list")
        return
    for index, joint in enumerate(joints):
        joint_path = f"{path}[{index}]"
        if not isinstance(joint, dict):
            errors.append(f"{joint_path} must be an object")
            continue
        _validate_object(joint, POSITION_FIELDS, joint_path, errors)
        _validate_number(joint.get("x"), f"{joint_path}.x", errors)
        _validate_number(joint.get("y"), f"{joint_path}.y", errors)


def _validate_group(
    group: Any,
    path: str,
    used_ids: Set[str],
    page_item_ids: Set[str],
    errors: List[str],
) -> None:
    if not isinstance(group, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(group, GROUP_FIELDS, path, errors)
    _validate_id(group.get("id"), f"{path}.id", used_ids, errors)
    _validate_item_id_list(group.get("items", []), f"{path}.items", page_item_ids, errors)
    if "zIndex" in group:
        _validate_integer(group["zIndex"], f"{path}.zIndex", errors, positive=False)
    if "customData" in group:
        _validate_data_array(group["customData"], f"{path}.customData", errors)
    if "linkedData" in group:
        _validate_data_array(group["linkedData"], f"{path}.linkedData", errors)


def _validate_layer(
    layer: Any,
    path: str,
    used_ids: Set[str],
    page_item_ids: Set[str],
    errors: List[str],
) -> None:
    if not isinstance(layer, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(layer, LAYER_FIELDS, path, errors)
    _validate_id(layer.get("id"), f"{path}.id", used_ids, errors)
    if not isinstance(layer.get("title"), str) or not layer.get("title"):
        errors.append(f"{path}.title must be a non-empty string")
    _validate_item_id_list(layer.get("items", []), f"{path}.items", page_item_ids, errors)
    if "layerIndex" in layer:
        _validate_integer(layer["layerIndex"], f"{path}.layerIndex", errors, positive=False)
    if "customData" in layer:
        _validate_data_array(layer["customData"], f"{path}.customData", errors)
    if "linkedData" in layer:
        _validate_data_array(layer["linkedData"], f"{path}.linkedData", errors)


def _validate_page_settings(settings: Any, path: str, errors: List[str]) -> None:
    if not isinstance(settings, dict):
        errors.append(f"{path} must be an object")
        return
    _validate_object(settings, PAGE_SETTINGS_FIELDS, path, errors)
    if "size" in settings:
        size = settings["size"]
        if not isinstance(size, dict):
            errors.append(f"{path}.size must be an object")
        else:
            _validate_object(size, PAGE_SIZE_FIELDS, f"{path}.size", errors)
            if size.get("type") == "custom":
                _validate_number(size.get("w"), f"{path}.size.w", errors)
                _validate_number(size.get("h"), f"{path}.size.h", errors)


def _validate_item_id_list(
    items: Any,
    path: str,
    page_item_ids: Set[str],
    errors: List[str],
) -> None:
    if not isinstance(items, list):
        errors.append(f"{path} must be a list")
        return
    for index, item_id in enumerate(items):
        if item_id not in page_item_ids:
            errors.append(f"{path}[{index}] must reference an item on the same page")


def _validate_data_array(value: Any, path: str, errors: List[str]) -> None:
    if not isinstance(value, list):
        errors.append(f"{path} must be a list")
        return
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            errors.append(f"{path}[{index}] must be an object")


def _validate_object(
    payload: Dict[str, Any],
    allowed_fields: Iterable[str],
    path: str,
    errors: List[str],
) -> None:
    allowed = set(allowed_fields)
    for key in payload:
        if key not in allowed:
            errors.append(f"{path}.{key} is not a supported Lucid import field")


def _validate_id(value: Any, path: str, used_ids: Set[str], errors: List[str]) -> str | None:
    if not isinstance(value, str) or not value:
        errors.append(f"{path} must be a non-empty string")
        return None
    if value in used_ids:
        errors.append(f"{path} duplicates Lucid id '{value}'")
    used_ids.add(value)
    return value


def _validate_enum(value: Any, allowed: Set[str], path: str, errors: List[str]) -> None:
    if value not in allowed:
        errors.append(f"{path} must be one of {sorted(allowed)}")


def _validate_number(value: Any, path: str, errors: List[str]) -> None:
    if not _is_number(value):
        errors.append(f"{path} must be a finite JSON number")


def _validate_integer(value: Any, path: str, errors: List[str], positive: bool = True) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        errors.append(f"{path} must be an integer")
    elif positive and value <= 0:
        errors.append(f"{path} must be positive")


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _validate_opacity(value: Any, path: str, errors: List[str]) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 100:
        errors.append(f"{path} must be an integer from 0 to 100")


def _validate_unit_number(value: Any, path: str, errors: List[str]) -> None:
    _validate_number(value, path, errors)
    if _is_number(value) and not 0 <= value <= 1:
        errors.append(f"{path} must be between 0 and 1")
