"""Miro REST API client."""
from __future__ import annotations

import time
from typing import Any, Dict, Iterable, List, Optional, Set
from urllib.parse import urljoin, urlparse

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
        allowed_resource_hosts: Optional[Iterable[str] | str] = None,
    ):
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.api_origin = self._origin(self.base_url, "Miro API base URL")
        if session is None:
            session = requests.Session()
            # Avoid picking up ambient .netrc, proxy, and CA-bundle behavior from
            # the user's shell. Enterprise proxy / TLS-trust support, if added
            # later, should be explicit and opt-in rather than inherited
            # silently. See skills/miro-to-lucid/references/security-invariants.md.
            session.trust_env = False
        self.session = session
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self.allowed_resource_hosts = self._resource_hosts(allowed_resource_hosts)

    @staticmethod
    def _parsed_absolute_url(path_or_url: str, purpose: str):
        parsed = urlparse(path_or_url)
        if parsed.scheme or parsed.netloc:
            if parsed.scheme != "https" or not parsed.netloc:
                raise ApiError(f"Miro {purpose} URL must be absolute HTTPS: {path_or_url}")
            if parsed.username or parsed.password:
                raise ApiError(f"Miro {purpose} URL must not include credentials: {path_or_url}")
            return parsed
        return None

    @classmethod
    def _origin(cls, url: str, purpose: str) -> tuple[str, str]:
        parsed = cls._parsed_absolute_url(url, purpose)
        if parsed is None:
            raise ApiError(f"Miro {purpose} URL must be absolute HTTPS: {url}")
        return parsed.scheme, parsed.netloc.lower()

    @classmethod
    def _host(cls, url: str, purpose: str) -> str:
        parsed = cls._parsed_absolute_url(url, purpose)
        if parsed is None or not parsed.hostname:
            raise ApiError(f"Miro {purpose} URL must include a host: {url}")
        return parsed.hostname.lower()

    def _resource_hosts(self, allowed_resource_hosts: Optional[Iterable[str] | str]) -> Set[str]:
        hosts = {self._host(self.base_url, "API base")}
        if not allowed_resource_hosts:
            return hosts
        values: Iterable[str]
        if isinstance(allowed_resource_hosts, str):
            values = allowed_resource_hosts.split(",")
        else:
            values = allowed_resource_hosts
        for value in values:
            candidate = str(value).strip()
            if not candidate:
                continue
            parsed = urlparse(candidate if "://" in candidate else f"https://{candidate}")
            host = parsed.hostname
            if host:
                hosts.add(host.lower())
        return hosts

    def _absolute_https_url(self, path_or_url: str, purpose: str) -> str:
        if self._parsed_absolute_url(path_or_url, purpose) is not None:
            return path_or_url
        return urljoin(f"{self.base_url}/", path_or_url.lstrip("/"))

    def _api_url(self, path_or_url: str) -> str:
        # Pagination "next" URLs from Miro responses are followed with the bearer
        # token attached. HTTPS and origin pinning here ensure a tampered or
        # unexpected response cannot redirect the token to another host. See
        # skills/miro-to-lucid/references/security-invariants.md.
        url = self._absolute_https_url(path_or_url, "API")
        if self._origin(url, "API") != self.api_origin:
            raise ApiError(f"Refusing untrusted Miro API URL outside configured origin: {url}")
        return url

    def _resource_url(self, path_or_url: str) -> str:
        # Image URLs embedded in board data are fetched with the bearer token
        # attached. Restrict to the configured Miro API host plus any user-
        # allowed extras via MIRO_ALLOWED_RESOURCE_HOSTS to prevent the token
        # from being sent to an arbitrary host that appeared in board content.
        url = self._absolute_https_url(path_or_url, "resource")
        host = self._host(url, "resource")
        if host not in self.allowed_resource_hosts:
            raise ApiError(f"Refusing untrusted Miro resource host: {host}")
        return url

    def _request(
        self,
        method: str,
        path_or_url: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        url = self._api_url(path_or_url)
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
        url = self._resource_url(path_or_url)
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
