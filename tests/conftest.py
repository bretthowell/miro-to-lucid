from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class FakeResponse:
    status_code: int
    payload: Dict[str, Any] = field(default_factory=dict)
    headers: Dict[str, str] = field(default_factory=dict)
    text: str = ""
    content: bytes = b""

    def json(self) -> Dict[str, Any]:
        return self.payload


class FakeSession:
    def __init__(self, responses: List[FakeResponse]):
        self.responses = list(responses)
        self.calls: List[Dict[str, Any]] = []

    def request(self, method: str, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append({"method": method, "url": url, **kwargs})
        return self.responses.pop(0)

    def post(self, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append({"method": "POST", "url": url, **kwargs})
        return self.responses.pop(0)

    def get(self, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append({"method": "GET", "url": url, **kwargs})
        return self.responses.pop(0)


def miro_item(
    item_id: str,
    item_type: str = "shape",
    x: float = 0,
    y: float = 0,
    width: float = 100,
    height: float = 80,
    **extra: Any,
) -> Dict[str, Any]:
    payload = {
        "id": item_id,
        "type": item_type,
        "position": {"x": x, "y": y, "origin": "center"},
        "geometry": {"width": width, "height": height},
        "data": {"content": f"<p>{item_id}</p>", "shape": "rectangle"},
        "style": {"fillColor": "#fff9b1", "borderColor": "#333333"},
    }
    payload.update(extra)
    return payload
