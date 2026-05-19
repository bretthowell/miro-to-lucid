"""Create `.lucid` Standard Import archives."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping
import zipfile

from config import LUCID_DOCUMENT_JSON_HARD_LIMIT_BYTES
from errors import PayloadTooLargeError


def create_lucid_archive(
    document_json: str,
    output_path: str,
    hard_limit_bytes: int = LUCID_DOCUMENT_JSON_HARD_LIMIT_BYTES,
    image_files: Mapping[str, bytes] | None = None,
) -> str:
    """Create a `.lucid` ZIP containing a root-level `document.json` file."""
    json.loads(document_json)
    size = len(document_json.encode("utf-8"))
    if size > hard_limit_bytes:
        raise PayloadTooLargeError(
            f"document.json is {size} bytes, exceeding hard limit {hard_limit_bytes} bytes."
        )

    path = Path(output_path)
    if path.suffix != ".lucid":
        path = path.with_suffix(".lucid")
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("document.json", document_json)
        for filename, content in sorted((image_files or {}).items()):
            safe_name = Path(filename).name
            if not safe_name:
                continue
            archive.writestr(f"images/{safe_name}", content)
    return str(path)
