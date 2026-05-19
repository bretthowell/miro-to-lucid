from __future__ import annotations

import json
import zipfile

import pytest

from errors import PayloadTooLargeError, RemoteAuthenticationError, TranslationError
from lucid.builder import build_document_json
from lucid.client import LucidClient
from lucid.models import LucidDocumentModel, LucidPage, LucidShape
from lucid.packager import create_lucid_archive
from miro.models import MiroBoardModel, MiroConnector, MiroItem
from tests.conftest import FakeResponse, FakeSession, miro_item
from translator.coordinate_mapper import translate_bounds
from translator.core import translate_board
from translator.shape_mapper import PLACEHOLDER_TEXT, translate_shape
from translator.style_mapper import translate_colors, translate_item_style


def test_translate_bounds_converts_center_origin_to_top_left():
    bounds = translate_bounds(
        {"x": 250, "y": -150, "origin": "center"},
        {"width": 100, "height": 80},
    )

    assert bounds == {"x": 200.0, "y": -190.0, "w": 100.0, "h": 80.0}


def test_translate_bounds_defaults_nonfinite_values():
    bounds = translate_bounds(
        {"x": float("inf"), "y": float("nan"), "origin": "center"},
        {"width": float("inf"), "height": -5},
    )

    assert bounds == {"x": -0.5, "y": -0.5, "w": 1.0, "h": 1.0}


def test_translate_colors_normalizes_hex_and_rgb_values():
    colors = translate_colors("#abc", "rgb(1, 2, 3)")

    assert colors["fill"]["color"] == "#AABBCC"
    assert colors["stroke"]["color"] == "#010203"
    assert "type" not in colors["stroke"]


def test_translate_item_style_normalizes_miro_stroke_enum_and_numeric_width():
    style = translate_item_style(
        {
            "fillColor": "#1c1c1e",
            "borderColor": "#fff",
            "borderStyle": "normal",
            "borderWidth": "2.0",
        }
    )

    assert style["stroke"] == {"color": "#FFFFFF", "width": 2, "style": "solid"}


def test_translate_item_style_coerces_fractional_or_invalid_stroke_widths():
    fractional = translate_item_style({"borderWidth": "2.5"})
    invalid = translate_item_style({"borderWidth": float("inf")})

    assert fractional["stroke"]["width"] == 2
    assert invalid["stroke"]["width"] == 1


def test_translate_shape_preserves_html_and_maps_rectangle():
    item = MiroItem.from_api(
        miro_item(
            "shape-1",
            data={"content": "<p>Hello<br>World</p>", "shape": "rectangle"},
            style={"fillColor": "#fff9b1", "borderColor": "#111111"},
        )
    )

    shape = translate_shape(item)

    assert shape.id == "shape_shape-1"
    assert shape.type == "rectangle"
    assert shape.text == "<p>Hello<br>World</p>"
    assert shape.style["fill"]["color"] == "#FFF9B1"


@pytest.mark.parametrize(
    ("miro_shape", "lucid_type"),
    [
        ("rhombus", "diamond"),
        ("flow_chart_process", "process"),
        ("flow_chart_input_output", "data"),
        ("flow_chart_document", "document"),
        ("flow_chart_multidocument", "multipleDocuments"),
        ("flow_chart_merge", "merge"),
        ("flow_chart_connector", "connector"),
        ("flow_chart_note_square", "note"),
    ],
)
def test_translate_shape_maps_miro_flowchart_shapes(miro_shape, lucid_type):
    item = MiroItem.from_api(
        miro_item(
            f"shape-{miro_shape}",
            data={"content": "<p>Label</p>", "shape": miro_shape},
        )
    )

    shape = translate_shape(item)

    assert shape.type == lucid_type
    build_document_json(LucidDocumentModel(pages=[LucidPage(id="page1", title="T", shapes=[shape])]))


def test_translate_shape_normalizes_rotation_to_lucid_range():
    item = MiroItem.from_api(
        miro_item("shape-rotated", geometry={"width": 100, "height": 80, "rotation": -45})
    )

    shape = translate_shape(item)

    assert shape.rotation == 315


def test_unknown_visual_item_becomes_placeholder():
    item = MiroItem.from_api(miro_item("card-1", item_type="app_card"))

    shape = translate_shape(item)

    assert shape.type == "rectangle"
    assert shape.text == PLACEHOLDER_TEXT
    assert shape.style["stroke"]["style"] == "dashed"


def test_miro_frame_maps_to_valid_lucid_container():
    item = MiroItem.from_api(miro_item("frame-1", item_type="frame", data={"title": "Frame"}))

    shape = translate_shape(item)

    assert shape.type == "rectangleContainer"
    assert shape.text == "Frame"
    assert shape.magnetize is True


def test_sticky_note_maps_to_standard_import_sticky_note():
    item = MiroItem.from_api(miro_item("sticky-1", item_type="sticky_note"))

    shape = translate_shape(item)

    assert shape.type == "stickyNote"


def test_text_shape_omits_style_that_lucid_text_blocks_do_not_accept():
    item = MiroItem.from_api(miro_item("text-1", item_type="text"))

    shape = translate_shape(item)

    assert shape.type == "text"
    assert shape.style == {}


def test_image_item_maps_to_lucid_image_block():
    item = MiroItem.from_api(
        miro_item(
            "image-1",
            item_type="image",
            data={"imageUrl": "https://example.com/image.png"},
        )
    )

    shape = translate_shape(item)

    assert shape.type == "image"
    assert shape.text == ""
    assert shape.image == {
        "type": "image",
        "url": "https://example.com/image.png",
        "imageScale": "fit",
    }
    assert shape.stroke["style"] == "solid"
    assert any(entry["key"] == "imageUrl" for entry in shape.customData)


def test_image_item_prefers_embedded_image_ref():
    item = MiroItem.from_api(
        miro_item(
            "image-1",
            item_type="image",
            data={"imageUrl": "https://example.com/image.png", "imageRef": "image-1.png"},
        )
    )

    shape = translate_shape(item)

    assert shape.type == "image"
    assert shape.image == {"type": "image", "ref": "image-1.png", "imageScale": "fit"}


def test_image_item_normalizes_miro_redirect_url_for_url_only_fallback():
    item = MiroItem.from_api(
        miro_item(
            "image-1",
            item_type="image",
            data={
                "imageUrl": "https://api.miro.com/v2/boards/b/resources/images/i?redirect=false"
            },
        )
    )

    shape = translate_shape(item)

    assert shape.image["url"].endswith("redirect=true")
    assert any(
        entry["key"] == "imageUrl" and entry["value"].endswith("redirect=true")
        for entry in shape.customData
    )


def test_blank_card_title_serializes_empty_text_and_no_visible_note():
    item = MiroItem.from_api(
        miro_item(
            "card-blank",
            item_type="card",
            data={"title": "<p><br /></p>"},
            style={"cardTheme": "#da0063"},
        )
    )

    document = translate_board(MiroBoardModel(id="b", name="Board", items=[item]))
    shape = json.loads(build_document_json(document))["pages"][0]["shapes"][0]

    assert shape["text"] == ""
    assert "note" not in shape


def test_translate_board_preserves_z_order_and_second_pass_connectors():
    items = [
        MiroItem.from_api(miro_item("top", x=300), index=2),
        MiroItem.from_api(miro_item("bottom", x=0), index=1),
    ]
    connectors = [
        MiroConnector.from_api(
            {"id": "c1", "startItem": {"id": "bottom"}, "endItem": {"id": "top"}},
            index=0,
        )
    ]
    board = MiroBoardModel(id="b", name="Board", items=items, connectors=connectors)

    document = translate_board(board)

    page = document.pages[0]
    assert [shape.original_id for shape in page.shapes] == ["bottom", "top"]
    assert page.lines[0].lineType == "straight"
    assert page.lines[0].endpoint1 == {
        "type": "shapeEndpoint",
        "style": "none",
        "shapeId": "shape_bottom",
    }
    assert page.lines[0].endpoint2 == {
        "type": "shapeEndpoint",
        "style": "arrow",
        "shapeId": "shape_top",
    }
    assert page.lines[0].stroke == {"color": "#333333", "width": 1, "style": "solid"}
    assert page.shapes[0].zIndex == 1
    assert page.lines[0].zIndex == 0


def test_translate_board_preserves_connector_shape_caps_caption_and_joints():
    items = [
        MiroItem.from_api(miro_item("left", x=0), index=0),
        MiroItem.from_api(miro_item("right", x=300), index=1),
    ]
    connector = MiroConnector.from_api(
        {
            "id": "c1",
            "shape": "elbowed",
            "startItem": {"id": "left", "snapTo": "right"},
            "endItem": {"id": "right", "snapTo": "left"},
            "captions": [{"content": "<p>yes</p>", "position": 0.25, "side": "top"}],
            "points": [{"x": 100, "y": 10}],
            "style": {
                "strokeColor": "#123456",
                "strokeStyle": "dotted",
                "strokeWidth": 4,
                "startStrokeCap": "circle",
                "endStrokeCap": "open_arrow",
            },
        },
        index=3,
    )

    document = translate_board(
        MiroBoardModel(id="b", name="Board", items=items, connectors=[connector])
    )

    line = document.pages[0].lines[0]
    assert line.lineType == "elbow"
    assert line.endpoint1["style"] == "closedCircle"
    assert line.endpoint1["position"] == {"x": 1.0, "y": 0.5}
    assert line.endpoint2["style"] == "openArrow"
    assert line.endpoint2["position"] == {"x": 0.0, "y": 0.5}
    assert line.text == [{"text": "<p>yes</p>", "position": 0.25, "side": "top"}]
    assert line.joints == [{"x": 100.0, "y": 10.0}]
    build_document_json(document)


def test_connector_replay_fixture_exercises_line_mapping():
    from miro.replay import load_replay_board

    board = load_replay_board("tests/fixtures/miro-connector-board")
    document = translate_board(board)
    page = document.pages[0]

    assert page.title == "Connector Fixture Board"
    assert [line.original_id for line in page.lines] == ["yes-line", "done-line"]
    assert page.lines[0].lineType == "elbow"
    assert page.lines[0].endpoint1["position"] == {"x": 1.0, "y": 0.5}
    assert page.lines[0].endpoint2["style"] == "openArrow"
    assert page.lines[0].joints == [{"x": 140.0, "y": -60.0}, {"x": 240.0, "y": -60.0}]
    assert page.lines[1].lineType == "curved"
    assert page.lines[1].endpoint2["position"] == {"x": 0.0, "y": 0.5}
    build_document_json(document)


def test_translate_board_creates_groups_layers_and_page_settings_for_parented_items():
    frame = MiroItem.from_api(
        miro_item("frame", item_type="frame", width=400, height=300, data={"title": "Frame"}),
        index=0,
    )
    child = MiroItem.from_api(
        miro_item(
            "child",
            x=100,
            y=80,
            parent={"id": "frame"},
            position={"x": 100, "y": 80, "origin": "center", "relativeTo": "parent_top_left"},
        ),
        index=1,
    )

    document = translate_board(MiroBoardModel(id="b", name="Board", items=[frame, child]))
    page = document.pages[0]

    assert page.settings == {"infiniteCanvas": True, "autoTiling": True}
    assert len(page.groups) == 1
    assert page.groups[0].items == ["shape_frame", "shape_child"]
    assert len(page.layers) == 1
    assert "group_frame" in page.layers[0].items
    payload = json.loads(build_document_json(document))["pages"][0]
    assert "note" not in payload["groups"][0]


def test_lucid_line_serializes_documented_fields_without_style():
    items = [
        MiroItem.from_api(miro_item("top", x=300), index=2),
        MiroItem.from_api(miro_item("bottom", x=0), index=1),
    ]
    connector = MiroConnector.from_api(
        {
            "id": "c1",
            "startItem": {"id": "bottom"},
            "endItem": {"id": "top"},
            "style": {"strokeColor": "rgb(1, 2, 3)", "strokeStyle": "dashed", "strokeWidth": 3},
        },
        index=0,
    )
    document = translate_board(
        MiroBoardModel(id="b", name="Board", items=items, connectors=[connector])
    )

    line = document.pages[0].lines[0].to_dict()

    assert line["lineType"] == "straight"
    assert "stroke" in line
    assert "style" not in line
    assert line["stroke"] == {"color": "#010203", "width": 3, "style": "dashed"}


def test_lucid_line_normalizes_stroke_enum_and_integer_width():
    items = [
        MiroItem.from_api(miro_item("top", x=300), index=2),
        MiroItem.from_api(miro_item("bottom", x=0), index=1),
    ]
    connector = MiroConnector.from_api(
        {
            "id": "c1",
            "startItem": {"id": "bottom"},
            "endItem": {"id": "top"},
            "style": {"strokeStyle": "normal", "strokeWidth": "2.5"},
        },
        index=0,
    )

    document = translate_board(
        MiroBoardModel(id="b", name="Board", items=items, connectors=[connector])
    )

    assert document.pages[0].lines[0].stroke == {"color": "#333333", "width": 2, "style": "solid"}


def test_translate_board_allocates_unique_ids_for_sanitized_collisions():
    items = [
        MiroItem.from_api(miro_item("a b"), index=0),
        MiroItem.from_api(miro_item("a/b"), index=1),
    ]
    document = translate_board(MiroBoardModel(id="b", name="Board", items=items))

    ids = [shape.id for shape in document.pages[0].shapes]

    assert ids[0] == "shape_a_b"
    assert ids[1].startswith("shape_a_b_")
    assert len(set(ids)) == 2
    build_document_json(document)


def test_translate_board_lays_out_origin_cards_inside_kanban_area():
    items = [
        MiroItem.from_api(miro_item("kanban", item_type="kanban", width=800, height=500), index=0),
        MiroItem.from_api(
            miro_item("card-1", item_type="card", width=320, height=60, style={"cardTheme": "#da0063"}),
            index=1,
        ),
        MiroItem.from_api(
            miro_item("card-2", item_type="card", width=320, height=88, style={"cardTheme": "#2dc75c"}),
            index=2,
        ),
    ]

    document = translate_board(MiroBoardModel(id="b", name="Board", items=items))

    shapes = {shape.original_id: shape for shape in document.pages[0].shapes}
    assert shapes["card-1"].boundingBox != shapes["card-2"].boundingBox
    assert shapes["card-1"].boundingBox["x"] >= shapes["kanban"].boundingBox["x"]
    assert shapes["card-1"].text == ""
    assert shapes["card-1"].style["fill"]["color"] == "#DA0063"
    assert shapes["card-1"].note


def test_translate_board_drops_connector_with_missing_endpoint_warning():
    board = MiroBoardModel(
        id="b",
        name="Board",
        items=[MiroItem.from_api(miro_item("s1"))],
        connectors=[
            MiroConnector.from_api(
                {"id": "c1", "startItem": {"id": "s1"}, "endItem": {"id": "missing"}},
                index=0,
            )
        ],
    )

    document = translate_board(board)

    assert document.pages[0].lines == []
    assert "Connector c1 was dropped" in document.warnings[0]


def test_build_document_json_is_compact_and_valid():
    document = LucidDocumentModel(
        pages=[
            LucidPage(
                id="page1",
                title="Board",
                shapes=[
                    LucidShape(
                        id="s1",
                        type="process",
                        boundingBox={"x": 1, "y": 2, "w": 3, "h": 4},
                    )
                ],
            )
        ]
    )

    document_json = build_document_json(document)

    assert "\n" not in document_json
    assert json.loads(document_json)["pages"][0]["shapes"][0]["id"] == "s1"


def test_build_document_json_rejects_nonfinite_payload_numbers():
    document = LucidDocumentModel(
        pages=[
            LucidPage(
                id="page1",
                title="Board",
                shapes=[
                    LucidShape(
                        id="s1",
                        type="process",
                        boundingBox={"x": float("nan"), "y": 2, "w": 3, "h": 4},
                    )
                ],
            )
        ]
    )

    with pytest.raises(TranslationError, match="finite JSON number"):
        build_document_json(document)


def test_shape_rotation_is_serialized_inside_bounding_box():
    document = LucidDocumentModel(
        pages=[
            LucidPage(
                id="page1",
                title="Board",
                shapes=[
                    LucidShape(
                        id="s1",
                        type="process",
                        boundingBox={"x": 1, "y": 2, "w": 3, "h": 4},
                        rotation=45,
                    )
                ],
            )
        ]
    )

    shape = json.loads(build_document_json(document))["pages"][0]["shapes"][0]
    assert shape["boundingBox"]["rotation"] == 45
    assert "rotation" not in shape


def test_packager_creates_root_document_json(tmp_path):
    document_json = '{"version":1,"product":"lucidchart","pages":[]}'

    archive_path = create_lucid_archive(document_json, str(tmp_path / "import"))

    assert archive_path.endswith(".lucid")
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.namelist() == ["document.json"]
        assert archive.read("document.json").decode("utf-8") == document_json


def test_packager_writes_embedded_images(tmp_path):
    document_json = '{"version":1,"product":"lucidchart","pages":[]}'

    archive_path = create_lucid_archive(
        document_json,
        str(tmp_path / "import"),
        image_files={"example.png": b"png-bytes"},
    )

    with zipfile.ZipFile(archive_path) as archive:
        assert sorted(archive.namelist()) == ["document.json", "images/example.png"]
        assert archive.read("images/example.png") == b"png-bytes"


def test_packager_rejects_hard_limit(tmp_path):
    with pytest.raises(PayloadTooLargeError):
        create_lucid_archive('{"a":"' + ("x" * 20) + '"}', str(tmp_path / "import.lucid"), hard_limit_bytes=10)


def test_lucid_client_enforces_temp_suffix_and_parent(tmp_path):
    archive_path = tmp_path / "import.lucid"
    archive_path.write_bytes(b"zip")
    session = FakeSession([FakeResponse(200, {"url": "https://lucid.app/doc"})])
    client = LucidClient("token", import_url="https://api.lucid.co/documents", session=session)

    url = client.upload_document(str(archive_path), "Roadmap", folder_id="folder-1")

    assert url == "https://lucid.app/doc"
    call = session.calls[0]
    assert call["headers"]["Authorization"] == "Bearer token"
    assert call["headers"]["Lucid-Api-Version"] == "1"
    assert call["data"]["title"].endswith(" [MIGRATION TEMP - PLEASE REVIEW]")
    assert call["data"]["parent"] == "folder-1"
    assert call["files"]["file"][0] == "import.lucid"


def test_lucid_client_derives_url_from_document_id(tmp_path):
    archive_path = tmp_path / "import.lucid"
    archive_path.write_bytes(b"zip")
    session = FakeSession([FakeResponse(200, {"id": "abc"})])
    client = LucidClient("token", session=session)

    assert client.upload_document(str(archive_path), "Roadmap") == "https://lucid.app/lucidchart/abc/edit"


def test_lucid_client_error_includes_response_body(tmp_path):
    archive_path = tmp_path / "import.lucid"
    archive_path.write_bytes(b"zip")
    session = FakeSession([FakeResponse(400, {}, text='{"message":"bad import"}')])
    client = LucidClient("token", session=session)

    with pytest.raises(Exception) as exc:
        client.upload_document(str(archive_path), "Roadmap")

    assert "HTTP 400" in str(exc.value)
    assert "bad import" in str(exc.value)


def test_lucid_client_raises_authentication_error_for_401(tmp_path):
    archive_path = tmp_path / "import.lucid"
    archive_path.write_bytes(b"zip")
    session = FakeSession([FakeResponse(401, {}, text='{"code":"unauthorized"}')])
    client = LucidClient("token", session=session)

    with pytest.raises(RemoteAuthenticationError) as exc:
        client.upload_document(str(archive_path), "Roadmap")

    assert "HTTP 401" in str(exc.value)
    assert "unauthorized" in str(exc.value)


def test_lucid_client_extracts_document_id_from_urls():
    assert (
        LucidClient.document_id_from_url(
            "https://lucid.app/lucidchart/b95aa7ce-8dcd-4b24-a1e7-7aa4766a2dd5/edit"
        )
        == "b95aa7ce-8dcd-4b24-a1e7-7aa4766a2dd5"
    )
    assert LucidClient.document_id_from_url("https://example.com/not-lucid") is None


def test_lucid_client_gets_and_trashes_document():
    session = FakeSession(
        [
            FakeResponse(200, {"documentId": "doc"}),
            FakeResponse(200, {"pages": []}),
            FakeResponse(204, {}),
        ]
    )
    client = LucidClient("token", import_url="https://api.lucid.co/documents", session=session)

    assert client.get_document("doc") == {"documentId": "doc"}
    assert client.get_document_contents("doc") == {"pages": []}
    client.trash_document("doc")

    assert session.calls[0]["method"] == "GET"
    assert session.calls[0]["url"] == "https://api.lucid.co/documents/doc"
    assert session.calls[1]["method"] == "GET"
    assert session.calls[1]["url"] == "https://api.lucid.co/documents/doc/contents"
    assert session.calls[2]["method"] == "POST"
    assert session.calls[2]["url"] == "https://api.lucid.co/documents/doc/trash"
