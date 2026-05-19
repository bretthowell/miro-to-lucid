#!/usr/bin/env python3
"""Build a timestamped distributable zip for the miro-to-lucid skill."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


BASE_VERSION = "1.0.0"
DEFAULT_SKILL_DIR = Path("skills") / "miro-to-lucid"
DEFAULT_DIST_DIR = Path("dist")
EXCLUDED_DIR_NAMES = {
    ".ai",
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    ".migration-runs",
    "dist",
}
EXCLUDED_FILE_NAMES = {
    ".DS_Store",
    ".env",
    ".miro-to-lucid-server.log",
    ".miro-to-lucid-server.pid",
    "SECURITY.md",
}
EXCLUDED_SUFFIXES = {".log", ".lucid", ".pid", ".pyc", ".zip"}


@dataclass(frozen=True)
class TreeHash:
    sha256: str
    file_count: int


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def filename_safe(value: str) -> str:
    return value.replace(":", "-")


def should_include(path: Path, root: Path, *, exclude_security: bool) -> bool:
    rel = path.relative_to(root)
    if any(part in EXCLUDED_DIR_NAMES for part in rel.parts[:-1]):
        return False
    excluded_names = EXCLUDED_FILE_NAMES if exclude_security else EXCLUDED_FILE_NAMES - {"SECURITY.md"}
    if path.name in excluded_names:
        return False
    if path.suffix in EXCLUDED_SUFFIXES:
        return False
    return path.is_file()


def iter_files(root: Path, *, exclude_security: bool = False) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*")
        if should_include(path, root, exclude_security=exclude_security)
    )


def hash_tree(root: Path) -> TreeHash:
    digest = hashlib.sha256()
    files = iter_files(root, exclude_security=True)
    for path in files:
        rel = path.relative_to(root).as_posix()
        data = path.read_bytes()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(len(data)).encode("ascii"))
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
    return TreeHash(sha256=digest.hexdigest(), file_count=len(files))


def zip_info(arcname: str, source: Path | None = None) -> ZipInfo:
    info = ZipInfo(arcname)
    if source is not None:
        stat = source.stat()
        info.date_time = datetime.fromtimestamp(stat.st_mtime).timetuple()[:6]
        mode = stat.st_mode & 0o777
    else:
        info.date_time = datetime.now().timetuple()[:6]
        mode = 0o644
    info.external_attr = (mode & 0xFFFF) << 16
    info.compress_type = ZIP_DEFLATED
    return info


def build_zip(skill_dir: Path, dist_dir: Path, base_version: str, timestamp: str) -> Path:
    skill_dir = skill_dir.resolve()
    dist_dir = dist_dir.resolve()
    if not skill_dir.is_dir():
        raise SystemExit(f"Skill directory not found: {skill_dir}")

    version = f"{base_version}-{timestamp}"
    filename_version = filename_safe(version)
    archive_path = dist_dir / f"miro-to-lucid-{filename_version}.zip"
    source_hash = hash_tree(skill_dir)
    metadata = {
        "name": "miro-to-lucid",
        "version": version,
        "filename_version": filename_version,
        "build_utc": timestamp,
        "source_hash_algorithm": "sha256-tree-v1",
        "source_hash_scope": "skill directory excluding generated/state/secrets/cache/archive files and SECURITY.md self-references",
        "source_hash": source_hash.sha256,
        "source_file_count": source_hash.file_count,
    }

    dist_dir.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
        for path in iter_files(skill_dir):
            rel = path.relative_to(skill_dir).as_posix()
            if rel == "VERSION":
                continue
            archive.write(path, f"miro-to-lucid/{rel}")
        archive.writestr(zip_info("miro-to-lucid/VERSION"), version + "\n")
        archive.writestr(
            zip_info("miro-to-lucid/BUILD-METADATA.json"),
            json.dumps(metadata, indent=2, sort_keys=True) + "\n",
        )

    latest_path = dist_dir / "latest-miro-to-lucid-zip.txt"
    latest_path.write_text(str(archive_path) + os.linesep, encoding="utf-8")
    print(f"Version: {version}")
    print(f"Source hash: {source_hash.sha256}")
    print(f"Files hashed: {source_hash.file_count}")
    print(f"Archive: {archive_path}")
    print(f"Latest pointer: {latest_path}")
    return archive_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a timestamped miro-to-lucid skill zip.")
    parser.add_argument("--skill-dir", type=Path, default=DEFAULT_SKILL_DIR)
    parser.add_argument("--dist-dir", type=Path, default=DEFAULT_DIST_DIR)
    parser.add_argument("--base-version", default=BASE_VERSION)
    parser.add_argument("--timestamp", default=utc_stamp())
    parser.add_argument("--hash-only", action="store_true", help="Print the source tree hash and do not build an archive.")
    parser.add_argument("--hash-root", type=Path, help="Hash this root instead of the skill directory.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    hash_root = (args.hash_root or args.skill_dir).resolve()
    if args.hash_only:
        source_hash = hash_tree(hash_root)
        print(source_hash.sha256)
        print(f"files={source_hash.file_count}")
        return 0
    build_zip(args.skill_dir, args.dist_dir, args.base_version, args.timestamp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
