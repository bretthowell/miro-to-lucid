"""Core Miro-to-Lucid translation pipeline."""
from __future__ import annotations

import hashlib
from typing import Dict, List, Set

from lucid.models import LucidDocumentModel, LucidGroup, LucidLayer, LucidLine, LucidPage
from miro.models import MiroBoardModel, MiroConnector, MiroItem, MiroPosition
from translator.shape_mapper import PLACEHOLDER_TEXT, stable_lucid_id, translate_shape
from translator.style_mapper import valid_color, valid_stroke_style, valid_stroke_width


def _allocate_lucid_id(prefix: str, original_id: str, used_ids: Set[str]) -> str:
    base_id = stable_lucid_id(prefix, original_id)
    if base_id not in used_ids:
        used_ids.add(base_id)
        return base_id

    digest = hashlib.sha1(str(original_id).encode("utf-8")).hexdigest()[:8]
    candidate = f"{base_id}_{digest}"
    counter = 2
    while candidate in used_ids:
        candidate = f"{base_id}_{digest}_{counter}"
        counter += 1
    used_ids.add(candidate)
    return candidate


def _line_stroke(connector: MiroConnector) -> Dict:
    stroke = (
        connector.style.get("strokeColor")
        or connector.style.get("borderColor")
        or connector.style.get("color")
        or "#333333"
    )
    return {
        "color": valid_color(str(stroke), "#333333"),
        "width": valid_stroke_width(
            connector.style.get("strokeWidth") or connector.style.get("borderWidth")
        ),
        "style": valid_stroke_style(connector.style.get("strokeStyle")),
    }


def _line_type(connector: MiroConnector) -> str:
    shape = (
        connector.raw.get("shape")
        or connector.data.get("shape")
        or connector.style.get("lineType")
        or connector.style.get("shape")
        or "straight"
    )
    value = str(shape).lower()
    if value in {"elbowed", "elbow"}:
        return "elbow"
    if value == "curved":
        return "curved"
    return "straight"


def _endpoint_style(value: object, default: str = "none") -> str:
    if value is None:
        return default
    normalized = str(value).strip().lower().replace("-", "_")
    mapping = {
        "none": "none",
        "no": "none",
        "no_arrow": "none",
        "arrow": "arrow",
        "triangle": "arrow",
        "filled_triangle": "arrow",
        "stealth": "arrow",
        "open_arrow": "openArrow",
        "hollow_arrow": "hollowArrow",
        "circle": "closedCircle",
        "filled_circle": "closedCircle",
        "open_circle": "openCircle",
        "square": "closedSquare",
        "filled_square": "closedSquare",
        "open_square": "openSquare",
        "diamond": "composition",
        "filled_diamond": "composition",
        "open_diamond": "aggregation",
    }
    return mapping.get(normalized, default)


def _connector_cap(connector: MiroConnector, names: tuple[str, ...], default: str) -> str:
    for source in (connector.style, connector.data, connector.raw):
        for name in names:
            if isinstance(source, dict) and source.get(name) is not None:
                return _endpoint_style(source.get(name), default)
    return default


def _relative_position(endpoint: object) -> Dict[str, float] | None:
    if not isinstance(endpoint, dict):
        return None
    if isinstance(endpoint.get("position"), dict):
        position = endpoint["position"]
        x = position.get("x")
        y = position.get("y")
    else:
        x = endpoint.get("x")
        y = endpoint.get("y")
    if isinstance(x, (int, float)) and isinstance(y, (int, float)) and 0 <= x <= 1 and 0 <= y <= 1:
        return {"x": float(x), "y": float(y)}
    snap_to = str(endpoint.get("snapTo") or endpoint.get("snap_to") or "").lower()
    snap_positions = {
        "top": {"x": 0.5, "y": 0.0},
        "right": {"x": 1.0, "y": 0.5},
        "bottom": {"x": 0.5, "y": 1.0},
        "left": {"x": 0.0, "y": 0.5},
        "center": {"x": 0.5, "y": 0.5},
        "middle": {"x": 0.5, "y": 0.5},
    }
    return snap_positions.get(snap_to)


def _shape_endpoint(
    connector: MiroConnector,
    source_endpoint_name: str,
    shape_id: str,
    style: str,
) -> Dict:
    endpoint = {
        "type": "shapeEndpoint",
        "style": style,
        "shapeId": shape_id,
    }
    source_endpoint = connector.raw.get(source_endpoint_name) or connector.data.get(source_endpoint_name)
    position = _relative_position(source_endpoint)
    if position is not None:
        endpoint["position"] = position
    return endpoint


def _strip_html(value: object) -> str:
    import html
    import re

    text = str(value or "")
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</p\s*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def _line_text(connector: MiroConnector) -> List[Dict]:
    captions = connector.raw.get("captions") or connector.data.get("captions") or []
    if isinstance(captions, dict):
        captions = [captions]
    if not isinstance(captions, list):
        return []
    text_items: List[Dict] = []
    for caption in captions:
        if not isinstance(caption, dict):
            continue
        text = caption.get("content") or caption.get("text") or caption.get("title") or ""
        if not text:
            continue
        position = caption.get("position", caption.get("relativePosition", 0.5))
        try:
            numeric_position = float(position)
        except (TypeError, ValueError):
            numeric_position = 0.5
        side = str(caption.get("side") or caption.get("verticalPosition") or "middle").lower()
        if side not in {"top", "middle", "bottom"}:
            side = "middle"
        text_items.append(
            {
                "text": str(text) if "<" in str(text) else _strip_html(text),
                "position": min(max(numeric_position, 0.0), 1.0),
                "side": side,
            }
        )
    return text_items


def _line_joints(connector: MiroConnector) -> List[Dict[str, float]]:
    points = (
        connector.raw.get("joints")
        or connector.raw.get("points")
        or connector.raw.get("controlPoints")
        or connector.data.get("joints")
        or connector.data.get("points")
        or connector.data.get("controlPoints")
        or []
    )
    if not isinstance(points, list):
        return []
    joints = []
    for point in points:
        if not isinstance(point, dict):
            continue
        try:
            x = float(point["x"])
            y = float(point["y"])
        except (KeyError, TypeError, ValueError):
            continue
        joints.append({"x": x, "y": y})
    return joints


def _absolute_center(
    item: MiroItem,
    item_by_id: Dict[str, MiroItem],
    cache: Dict[str, tuple[float, float]],
) -> tuple[float, float]:
    if item.id in cache:
        return cache[item.id]
    x = item.position.x
    y = item.position.y
    if item.position.origin.lower() in {"top-left", "top_left", "left-top", "left_top"}:
        x += item.geometry.width / 2
        y += item.geometry.height / 2
    if item.parent_id and item.parent_id in item_by_id:
        parent = item_by_id[item.parent_id]
        parent_center = _absolute_center(parent, item_by_id, cache)
        parent_top_left = (
            parent_center[0] - parent.geometry.width / 2,
            parent_center[1] - parent.geometry.height / 2,
        )
        x = parent_top_left[0] + item.position.x
        y = parent_top_left[1] + item.position.y
    cache[item.id] = (x, y)
    return x, y


def _with_absolute_position(
    item: MiroItem,
    item_by_id: Dict[str, MiroItem],
    cache: Dict[str, tuple[float, float]],
) -> MiroItem:
    if not item.parent_id:
        return item
    x, y = _absolute_center(item, item_by_id, cache)
    return MiroItem(
        id=item.id,
        type=item.type,
        data=item.data,
        style=item.style,
        position=MiroPosition(x=x, y=y, origin="center", relative_to="canvas_center"),
        geometry=item.geometry,
        parent_id=item.parent_id,
        z_index=item.z_index,
        raw=item.raw,
    )


def _layout_kanban_cards(items: List[MiroItem]) -> Dict[str, MiroItem]:
    kanban = next((item for item in items if item.type == "kanban" and item.has_geometry), None)
    if kanban is None:
        return {}
    cards = [
        item
        for item in sorted(items, key=lambda source_item: source_item.z_index)
        if item.type == "card" and item.has_geometry and item.position.x == 0 and item.position.y == 0
    ]
    if not cards:
        return {}

    gap = 24.0
    left_padding = 32.0
    top_padding = 116.0
    card_width = max(max(card.geometry.width for card in cards), 1.0)
    columns = max(1, int((kanban.geometry.width - left_padding * 2 + gap) // (card_width + gap)))
    columns = min(columns, len(cards), 4)
    column_tops = [kanban.position.y - kanban.geometry.height / 2 + top_padding for _ in range(columns)]
    kanban_left = kanban.position.x - kanban.geometry.width / 2
    laid_out: Dict[str, MiroItem] = {}

    for index, card in enumerate(cards):
        column = index % columns
        x = kanban_left + left_padding + column * (card_width + gap) + card.geometry.width / 2
        y = column_tops[column] + card.geometry.height / 2
        column_tops[column] += card.geometry.height + gap
        laid_out[card.id] = MiroItem(
            id=card.id,
            type=card.type,
            data=card.data,
            style=card.style,
            position=MiroPosition(x=x, y=y, origin="center", relative_to="canvas_center"),
            geometry=card.geometry,
            parent_id=card.parent_id,
            z_index=card.z_index,
            raw=card.raw,
        )
    return laid_out


def _translate_connector(
    connector: MiroConnector,
    id_map: Dict[str, str],
    warnings: List[str],
) -> LucidLine | None:
    if not connector.start_item_id or not connector.end_item_id:
        warnings.append(f"Connector {connector.id} was dropped because it lacks item endpoints.")
        return None
    start_id = id_map.get(connector.start_item_id)
    end_id = id_map.get(connector.end_item_id)
    if not start_id or not end_id:
        warnings.append(
            f"Connector {connector.id} was dropped because one or both endpoints were not migrated."
        )
        return None
    return LucidLine(
        id=stable_lucid_id("line", connector.id),
        lineType=_line_type(connector),
        endpoint1=_shape_endpoint(
            connector,
            "startItem",
            start_id,
            _connector_cap(connector, ("startStrokeCap", "startCap", "startConnectorShape"), "none"),
        ),
        endpoint2=_shape_endpoint(
            connector,
            "endItem",
            end_id,
            _connector_cap(connector, ("endStrokeCap", "endCap", "endConnectorShape"), "arrow"),
        ),
        stroke=_line_stroke(connector),
        text=_line_text(connector),
        joints=_line_joints(connector),
        zIndex=connector.z_index,
        customData=[
            {"key": "miro_id", "value": connector.id},
            {"key": "miro_type", "value": "connector"},
        ],
        original_id=connector.id,
    )


def translate_board(miro_board: MiroBoardModel) -> LucidDocumentModel:
    """Translate a full Miro board to a Lucid Standard Import model."""
    warnings: List[str] = list(miro_board.warnings)
    sorted_items = sorted(miro_board.items, key=lambda item: item.z_index)
    shapes = []
    id_map: Dict[str, str] = {}
    used_ids: Set[str] = set()
    item_by_id = {item.id: item for item in miro_board.items}
    position_cache: Dict[str, tuple[float, float]] = {}
    layout_overrides = _layout_kanban_cards(miro_board.items)

    for item in sorted_items:
        if not item.has_geometry:
            warnings.append(f"Item {item.id} ({item.type}) was skipped because it has no geometry.")
            continue
        positioned_item = layout_overrides.get(item.id) or _with_absolute_position(
            item,
            item_by_id,
            position_cache,
        )
        shape = translate_shape(positioned_item)
        shape.id = _allocate_lucid_id("shape", item.id, used_ids)
        if shape.text == PLACEHOLDER_TEXT:
            warnings.append(
                f"Item {item.id} ({item.type}) was replaced with an unsupported-element placeholder."
            )
        elif item.type not in {"shape", "sticky_note", "text", "frame"}:
            warnings.append(f"Item {item.id} ({item.type}) was approximated for Lucid import.")
        shapes.append(shape)
        id_map[item.id] = shape.id

    lines = []
    for connector in sorted(miro_board.connectors, key=lambda item: item.z_index):
        line = _translate_connector(connector, id_map, warnings)
        if line is not None:
            line.id = _allocate_lucid_id("line", connector.id, used_ids)
            lines.append(line)

    groups = []
    children_by_parent: Dict[str, List[str]] = {}
    for item in sorted_items:
        if item.parent_id and item.id in id_map and item.parent_id in id_map:
            children_by_parent.setdefault(item.parent_id, []).append(id_map[item.id])
    for parent_id, child_ids in sorted(children_by_parent.items()):
        group_id = _allocate_lucid_id("group", parent_id, used_ids)
        groups.append(
            LucidGroup(
                id=group_id,
                items=[id_map[parent_id], *child_ids],
                note=f"Miro parent/child relationship for {parent_id}",
                zIndex=item_by_id[parent_id].z_index if parent_id in item_by_id else 0,
                customData=[
                    {"key": "miro_parent_id", "value": parent_id},
                    {"key": "miro_relationship", "value": "parent_children"},
                ],
            )
        )

    layer_items = [shape.id for shape in shapes] + [line.id for line in lines] + [group.id for group in groups]
    layers = [
        LucidLayer(
            id=_allocate_lucid_id("layer", miro_board.id, used_ids),
            title="Imported Miro content",
            items=layer_items,
            layerIndex=0,
            customData=[{"key": "miro_board_id", "value": miro_board.id}],
        )
    ] if layer_items else []

    page = LucidPage(
        id="page1",
        title=miro_board.name or "Imported Board",
        shapes=shapes,
        lines=lines,
        groups=groups,
        layers=layers,
        settings={"infiniteCanvas": True, "autoTiling": True},
        customData=[{"key": "miro_board_id", "value": miro_board.id}],
    )
    return LucidDocumentModel(
        pages=[page],
        warnings=warnings,
        image_files=dict(miro_board.image_assets),
    )
