"""Lucid Standard Import JSON builder."""
from __future__ import annotations

import json

from errors import TranslationError
from lucid.models import LucidDocumentModel
from lucid.validator import validate_document_payload


def build_document_json(document: LucidDocumentModel) -> str:
    """Serialize the Lucid document model into compact `document.json` text."""
    payload = document.to_dict()
    validate_document_payload(payload)
    try:
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except ValueError as exc:
        raise TranslationError(f"Lucid document contains invalid JSON numeric values: {exc}") from exc
