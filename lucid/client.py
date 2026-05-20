"""
Interacts with the Lucid Standard Import API.
"""
from __future__ import annotations

import re
from typing import Optional

import requests

from config import TEMP_TITLE_SUFFIX
from errors import ApiError, RemoteAuthenticationError


class LucidClient:
    def __init__(
        self,
        token: str,
        import_url: str = "https://api.lucid.co/documents",
        api_version: str = "1",
        session: Optional[requests.Session] = None,
        timeout_seconds: float = 30.0,
    ):
        self.token = token
        self.import_url = import_url
        self.api_version = api_version
        self.session = session or requests.Session()
        self.timeout_seconds = timeout_seconds

    @staticmethod
    def document_id_from_url(url: str) -> Optional[str]:
        match = re.search(
            r"lucid\.app/(?:lucidchart|lucidspark|documents)/([0-9a-fA-F-]{36})(?:/|$)",
            str(url),
        )
        return match.group(1) if match else None

    @staticmethod
    def temporary_title(title: str) -> str:
        """Append the migration-temp suffix unless already present.

        Review/safety invariant: every uploaded document carries a visible
        "[MIGRATION TEMP - PLEASE REVIEW]" suffix so users see imports as
        temporary and review them before treating any content as authoritative.
        This supports the SECURITY.md residual-risk language about generated
        Lucid output potentially differing from the source board. See
        skills/miro-to-lucid/references/security-invariants.md.
        """
        return title if title.endswith(TEMP_TITLE_SUFFIX) else f"{title}{TEMP_TITLE_SUFFIX}"

    def upload_document(self, archive_path: str, title: str, folder_id: Optional[str] = None) -> str:
        """
        Posts the standard import file to the Lucid API.
        
        ENFORCED BEHAVIOR:
        The `title` parameter provided to the API will automatically be appended 
        with " [MIGRATION TEMP - PLEASE REVIEW]" to ensure the user understands 
        this is a raw automated import requiring their validation.
        
        Returns the direct URL to the new document.
        """
        data = {
            "title": self.temporary_title(title),
            "product": "lucidchart",
        }
        if folder_id:
            data["parent"] = folder_id

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Lucid-Api-Version": self.api_version,
            "Accept": "application/json",
        }
        with open(archive_path, "rb") as archive:
            response = self.session.post(
                self.import_url,
                headers=headers,
                data=data,
                files={
                    "file": (
                        "import.lucid",
                        archive,
                        "x-application/vnd.lucid.standardImport",
                    )
                },
                timeout=self.timeout_seconds,
        )
        if response.status_code >= 400:
            raise self._api_error(response, "Lucid import failed")
        payload = response.json()
        url = (
            payload.get("url")
            or payload.get("documentUrl")
            or payload.get("editUrl")
            or payload.get("webUrl")
        )
        if url:
            return str(url)
        document_id = payload.get("id") or payload.get("documentId")
        if document_id:
            return f"https://lucid.app/lucidchart/{document_id}/edit"
        raise ApiError("Lucid import response did not include a document URL or ID.")

    def get_document(self, document_id: str) -> dict:
        """Fetch document metadata without modifying the document."""
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Lucid-Api-Version": self.api_version,
            "Accept": "application/json",
        }
        response = self.session.get(
            f"{self.import_url.rstrip('/')}/{document_id}",
            headers=headers,
            timeout=self.timeout_seconds,
        )
        if response.status_code >= 400:
            raise self._api_error(response, "Lucid document lookup failed")
        return response.json()

    def get_document_contents(self, document_id: str) -> dict:
        """Fetch document contents without modifying the document."""
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Lucid-Api-Version": self.api_version,
            "Accept": "application/json",
        }
        response = self.session.get(
            f"{self.import_url.rstrip('/')}/{document_id}/contents",
            headers=headers,
            timeout=self.timeout_seconds,
        )
        if response.status_code >= 400:
            raise self._api_error(response, "Lucid document contents lookup failed")
        return response.json()

    def trash_document(self, document_id: str) -> None:
        """Move a Lucid document to trash for the authenticated user."""
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Lucid-Api-Version": self.api_version,
            "Accept": "application/json",
        }
        response = self.session.post(
            f"{self.import_url.rstrip('/')}/{document_id}/trash",
            headers=headers,
            timeout=self.timeout_seconds,
        )
        if response.status_code >= 400:
            raise self._api_error(response, "Lucid document trash failed")

    @staticmethod
    def _api_error(response: requests.Response, prefix: str) -> ApiError:
        details = getattr(response, "text", "") or ""
        if not details:
            try:
                details = str(response.json())
            except ValueError:
                details = ""
        details = details[:1000]
        suffix = f" Response body: {details}" if details else ""
        if response.status_code == 401:
            return RemoteAuthenticationError(f"{prefix} with HTTP {response.status_code}.{suffix}")
        return ApiError(f"{prefix} with HTTP {response.status_code}.{suffix}")
