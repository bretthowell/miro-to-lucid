from __future__ import annotations

import pytest

from errors import ApiError
from miro.client import MiroClient
from miro.extractor import extract_board
from miro.models import MiroBoardModel, MiroItem
from miro.replay import load_replay_board
from migration_report import format_migration_report, write_source_snapshot
from tests.conftest import FakeResponse, FakeSession, miro_item
from translator.core import translate_board


def test_miro_client_paginates_items_with_links_next():
    session = FakeSession(
        [
            FakeResponse(
                200,
                {
                    "data": [miro_item("a")],
                    "links": {"next": "https://api.miro.com/v2/boards/b/items?cursor=next"},
                },
            ),
            FakeResponse(200, {"data": [miro_item("b")]}),
        ]
    )
    client = MiroClient("token", session=session)

    items = client.get_board_items("board")

    assert [item["id"] for item in items] == ["a", "b"]
    assert session.calls[0]["params"]["limit"] == 50
    assert session.calls[1]["url"].endswith("cursor=next")


def test_miro_client_fetches_connectors_from_dedicated_endpoint():
    session = FakeSession([FakeResponse(200, {"data": [{"id": "c1"}]})])
    client = MiroClient("token", session=session)

    connectors = client.get_board_connectors("board")

    assert connectors == [{"id": "c1"}]
    assert session.calls[0]["url"] == "https://api.miro.com/v2/boards/board/connectors"


def test_miro_client_fetches_binary_resource():
    session = FakeSession([FakeResponse(200, {}, {"Content-Type": "image/png"}, content=b"png")])
    client = MiroClient("token", session=session)

    content, content_type = client.get_binary("https://api.miro.com/image")

    assert content == b"png"
    assert content_type == "image/png"
    assert session.calls[0]["headers"]["Accept"] == "image/*,*/*"


def test_miro_client_retries_rate_limit(monkeypatch):
    session = FakeSession(
        [
            FakeResponse(429, {}, {"Retry-After": "0"}),
            FakeResponse(200, {"data": []}),
        ]
    )
    sleeps = []
    monkeypatch.setattr("miro.client.time.sleep", lambda value: sleeps.append(value))
    client = MiroClient("token", session=session, max_retries=1)

    assert client.list_boards() == []
    assert sleeps == [0.0]
    assert len(session.calls) == 2


def test_miro_client_raises_api_error_on_non_retryable_failure():
    session = FakeSession([FakeResponse(401, {"message": "bad token"})])
    client = MiroClient("token", session=session)

    with pytest.raises(ApiError):
        client.list_boards()


def test_extract_board_combines_metadata_items_and_connectors():
    session = FakeSession(
        [
            FakeResponse(200, {"id": "board", "name": "Roadmap"}),
            FakeResponse(200, {"data": [miro_item("s1")]}),
            FakeResponse(
                200,
                {
                    "data": [
                        {
                            "id": "conn1",
                            "startItem": {"id": "s1"},
                            "endItem": {"id": "s2"},
                        }
                    ]
                },
            ),
        ]
    )
    client = MiroClient("token", session=session)

    board = extract_board(client, "board")

    assert board.id == "board"
    assert board.name == "Roadmap"
    assert board.items[0].id == "s1"
    assert board.connectors[0].id == "conn1"
    assert board.connectors[0].start_item_id == "s1"
    assert board.connectors[0].end_item_id == "s2"


def test_extract_board_caches_image_assets_and_refs():
    image_item = miro_item(
        "image-1",
        item_type="image",
        data={
            "imageUrl": "https://api.miro.com/v2/boards/board/resources/images/img?redirect=false"
        },
    )
    session = FakeSession(
        [
            FakeResponse(200, {"id": "board", "name": "Roadmap"}),
            FakeResponse(200, {"data": [image_item]}),
            FakeResponse(200, {"data": []}),
            FakeResponse(200, {}, {"Content-Type": "image/png"}, content=b"png-bytes"),
        ]
    )
    client = MiroClient("token", session=session)

    board = extract_board(client, "board")

    assert board.items[0].data["imageRef"] == "image-1.png"
    assert board.image_assets == {"image-1.png": b"png-bytes"}
    assert session.calls[-1]["url"].endswith("redirect=true")


def test_source_snapshot_and_replay_preserve_image_assets(tmp_path):
    item = MiroItem.from_api(
        miro_item("image-1", item_type="image", data={"imageRef": "image-1.png"})
    )
    board = MiroBoardModel(
        id="board",
        name="Board",
        items=[item],
        image_assets={"image-1.png": b"png-bytes"},
    )

    write_source_snapshot(board, tmp_path)
    loaded = load_replay_board(str(tmp_path))

    assert loaded.items[0].data["imageRef"] == "image-1.png"
    assert loaded.image_assets == {"image-1.png": b"png-bytes"}


def test_report_distinguishes_cached_and_url_only_images():
    cached_item = MiroItem.from_api(
        miro_item("image-1", item_type="image", data={"imageRef": "image-1.png"})
    )
    url_item = MiroItem.from_api(
        miro_item(
            "image-2",
            item_type="image",
            data={"imageUrl": "https://api.miro.com/private-image"},
            x=200,
        )
    )
    board = MiroBoardModel(
        id="board",
        name="Board",
        items=[cached_item, url_item],
        image_assets={"image-1.png": b"png-bytes"},
    )

    report = format_migration_report(
        board,
        [translate_board(board)],
        [],
        dry_run=True,
    )

    assert "[WARN] Image asset durability" in report
    assert "1 of 2 image item(s) have cached bytes" in report
    assert "1 use embedded cached bytes and 1 rely on external/private source URLs" in report
