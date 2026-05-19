"""Miro REST API client."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import requests

from errors import ApiError


class MiroClient:
    def __init__(
        self,
        token: str,
        base_url: str = "https://api.miro.com",
        session: Optional[requests.Session] = None,
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        backoff_seconds: float = 0.5,
    ):
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds

    def _url(self, path_or_url: str) -> str:
        if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
            return path_or_url
        return urljoin(f"{self.base_url}/", path_or_url.lstrip("/"))

    def _request(
        self,
        method: str,
        path_or_url: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        url = self._url(path_or_url)
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }
        last_status = None
        for attempt in range(self.max_retries + 1):
            response = self.session.request(
                method,
                url,
                headers=headers,
                params=params,
                timeout=self.timeout_seconds,
            )
            last_status = response.status_code
            if response.status_code not in (429, 500, 502, 503, 504):
                break
            if attempt == self.max_retries:
                break
            retry_after = response.headers.get("Retry-After")
            delay = float(retry_after) if retry_after else self.backoff_seconds * (2**attempt)
            time.sleep(delay)

        if response.status_code >= 400:
            raise ApiError(f"Miro API request failed with HTTP {last_status}: {url}")
        return response.json()

    def get_binary(self, path_or_url: str) -> tuple[bytes, str]:
        """Fetch a binary Miro resource with the current bearer token."""
        url = self._url(path_or_url)
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "image/*,*/*",
        }
        response = self.session.request(
            "GET",
            url,
            headers=headers,
            timeout=self.timeout_seconds,
        )
        if response.status_code >= 400:
            raise ApiError(f"Miro binary request failed with HTTP {response.status_code}: {url}")
        return response.content, response.headers.get("Content-Type", "")

    def _paginate(self, path: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        next_url: Optional[str] = path
        next_params = {"limit": 50}
        if params:
            next_params.update(params)

        seen_cursors = set()
        while next_url:
            payload = self._request("GET", next_url, params=next_params)
            data = payload.get("data", [])
            if not isinstance(data, list):
                raise ApiError("Miro paginated response did not include a data list.")
            results.extend(data)

            links = payload.get("links") or {}
            link_next = links.get("next") if isinstance(links, dict) else None
            cursor = payload.get("cursor") or payload.get("nextCursor")
            if link_next:
                next_url = str(link_next)
                next_params = {}
            elif cursor and cursor not in seen_cursors:
                seen_cursors.add(cursor)
                next_url = path
                next_params = {"limit": 50, "cursor": cursor}
                if params:
                    next_params.update(params)
            else:
                next_url = None
        return results

    def list_boards(self) -> List[Dict[str, Any]]:
        """Fetch all boards visible to the authenticated user."""
        return self._paginate("/v2/boards")

    def get_board(self, board_id: str) -> Dict[str, Any]:
        """Fetch basic board metadata."""
        return self._request("GET", f"/v2/boards/{board_id}")

    def get_board_items(self, board_id: str) -> List[Dict[str, Any]]:
        """Fetch all non-connector board items."""
        return self._paginate(f"/v2/boards/{board_id}/items")

    def get_board_connectors(self, board_id: str) -> List[Dict[str, Any]]:
        """Fetch all board connectors from Miro's dedicated connector endpoint."""
        return self._paginate(f"/v2/boards/{board_id}/connectors")
