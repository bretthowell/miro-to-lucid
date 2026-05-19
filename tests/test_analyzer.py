from __future__ import annotations

import pytest

from errors import ChunkingError
from miro.analyzer import can_spatially_chunk, estimate_json_size, perform_spatial_chunking
from tests.conftest import miro_item


def connector(connector_id: str, start: str, end: str) -> dict:
    return {
        "id": connector_id,
        "type": "connector",
        "startItem": {"id": start},
        "endItem": {"id": end},
    }


def test_estimate_json_size_returns_positive_overhead():
    items = [miro_item("a")]

    assert estimate_json_size(items) > 512


def test_can_spatially_chunk_detects_distinct_clusters():
    items = [miro_item("a", x=0, y=0), miro_item("b", x=1000, y=0)]

    assert can_spatially_chunk(items)


def test_perform_spatial_chunking_keeps_same_cluster_connector():
    items = [
        miro_item("a", x=0, y=0),
        miro_item("b", x=50, y=0),
        miro_item("c", x=1000, y=0),
        connector("c1", "a", "b"),
        connector("c2", "a", "c"),
    ]

    chunks = perform_spatial_chunking(items)

    assert len(chunks) == 2
    chunk_with_a = next(chunk for chunk in chunks if any(item["id"] == "a" for item in chunk))
    assert any(item["id"] == "c1" for item in chunk_with_a)
    assert not any(item["id"] == "c2" for chunk in chunks for item in chunk)


def test_enclosing_frame_does_not_prevent_child_chunking_and_is_duplicated():
    frame = miro_item("frame", item_type="frame", x=500, y=0, width=1300, height=300)
    items = [frame, miro_item("a", x=0, y=0), miro_item("b", x=1000, y=0)]

    chunks = perform_spatial_chunking(items)

    assert len(chunks) == 2
    assert all(any(item["id"] == "frame" for item in chunk) for chunk in chunks)


def test_perform_spatial_chunking_rejects_single_cluster():
    items = [miro_item("a", x=0, y=0), miro_item("b", x=50, y=0)]

    with pytest.raises(ChunkingError):
        perform_spatial_chunking(items)


def test_perform_spatial_chunking_rejects_more_than_five_chunks():
    items = [miro_item(f"s{index}", x=index * 1000, y=0) for index in range(6)]

    with pytest.raises(ChunkingError):
        perform_spatial_chunking(items)
