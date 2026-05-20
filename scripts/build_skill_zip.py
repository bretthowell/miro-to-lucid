#!/usr/bin/env python3
"""Build a timestamped distributable archive for the miro-to-lucid skill.

The build produces two byte-identical artifacts side by side:

- ``miro-to-lucid-<version>.zip`` — the canonical release artifact that the
  GitHub Release workflow attaches to tagged releases. Familiar to anyone who
  unzips it with standard tooling.
- ``miro-to-lucid-<version>.skill`` — the same archive renamed to ``.skill``,
  the extension Anthropic's skill-creator plugin produces and that Claude
  Desktop / Claude Code skill installers accept directly.

Tools that previously consumed the ``.zip`` keep working unchanged. The
``.skill`` is provided so users on Claude harnesses don't have to rename the
artifact before installing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


BASE_VERSION = "1.0.0"
DEFAULT_SKILL_DIR = Path("skills") / "miro-to-lucid"
DEFAULT_DIST_DIR = Path("dist")
SOURCE_SNAPSHOT_REL = Path("references") / "source"
# Keep run archives, caches, editor state, and stray bytecode out of the distributable.
EXCLUDED_DIR_NAMES = {
    ".ai",
    ".claude",
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    ".migration-runs",
    "dist",
}
# Local secrets and server-runtime state must never ship. SECURITY.md is listed
# here so it is excluded from the source-tree hash (see hash_tree below), but it
# is re-included in the shipped archive via exclude_security=False so reviewers
# can read the disposition from the bundle.
EXCLUDED_FILE_NAMES = {
    ".DS_Store",
    ".env",
    ".miro-to-lucid-server.log",
    ".miro-to-lucid-server.pid",
    "SECURITY.md",
}
# Generated archives, logs, and PID files are build outputs, not inputs.
EXCLUDED_SUFFIXES = {".log", ".lucid", ".pid", ".pyc", ".skill", ".zip"}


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


def git_tracked_files(project_root: Path) -> list[Path] | None:
    """Return git-tracked paths relative to project_root, or None outside git."""
    try:
        result = subprocess.run(
            ["git", "-C", str(project_root), "ls-files", "-z"],
            check=True,
            capture_output=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return [
        Path(value)
        for value in result.stdout.decode("utf-8").split("\0")
        if value
    ]


def source_snapshot_files(project_root: Path) -> list[Path]:
    """Return project files that should appear under references/source.

    The source snapshot is generated at package time from the current tracked
    project source. It intentionally excludes the skill directory itself so the
    package does not contain a recursive copy of `skills/miro-to-lucid`.
    """
    tracked_files = git_tracked_files(project_root)
    if tracked_files is None:
        candidates = [
            path.relative_to(project_root)
            for path in project_root.rglob("*")
            if path.is_file()
        ]
    else:
        candidates = tracked_files

    files: list[Path] = []
    for rel in candidates:
        if not rel.parts or rel.parts[0] == "skills":
            continue
        path = project_root / rel
        if should_include(path, project_root, exclude_security=False):
            files.append(rel)
    return sorted(files)


def compose_build_skill_tree(skill_dir: Path, project_root: Path, temp_root: Path) -> Path:
    """Copy the skill to a temp tree and regenerate its source snapshot there."""
    build_skill_dir = temp_root / skill_dir.name
    shutil.copytree(skill_dir, build_skill_dir)

    snapshot_dir = build_skill_dir / SOURCE_SNAPSHOT_REL
    if snapshot_dir.exists():
        shutil.rmtree(snapshot_dir)
    snapshot_dir.mkdir(parents=True, exist_ok=True)

    for rel in source_snapshot_files(project_root):
        source = project_root / rel
        target = snapshot_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    return build_skill_dir


def hash_tree(root: Path) -> TreeHash:
    digest = hashlib.sha256()
    # Exclude SECURITY.md from the hash so reviewers can append second/third
    # opinion audit sections without invalidating the documented source_hash.
    # See the SECURITY.md frontmatter for the documented hash scope.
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


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_checksums(dist_dir: Path, filename_version: str, artifacts: list[Path]) -> Path:
    checksums_path = dist_dir / f"miro-to-lucid-{filename_version}.SHA256SUMS"
    lines = [
        f"{file_sha256(path)}  {path.name}"
        for path in sorted(artifacts, key=lambda item: item.name)
    ]
    checksums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    latest_checksums_path = dist_dir / "latest-miro-to-lucid-checksums.txt"
    latest_checksums_path.write_text(str(checksums_path) + os.linesep, encoding="utf-8")
    return checksums_path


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


def build_zip(
    skill_dir: Path,
    dist_dir: Path,
    base_version: str,
    timestamp: str,
    project_root: Path,
) -> Path:
    skill_dir = skill_dir.resolve()
    dist_dir = dist_dir.resolve()
    project_root = project_root.resolve()
    if not skill_dir.is_dir():
        raise SystemExit(f"Skill directory not found: {skill_dir}")

    version = f"{base_version}-{timestamp}"
    filename_version = filename_safe(version)
    archive_path = dist_dir / f"miro-to-lucid-{filename_version}.zip"
    skill_alias_path = dist_dir / f"miro-to-lucid-{filename_version}.skill"

    dist_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="miro-to-lucid-skill-") as temp_name:
        build_skill_dir = compose_build_skill_tree(
            skill_dir,
            project_root,
            Path(temp_name),
        )
        source_hash = hash_tree(build_skill_dir)
        metadata = {
            "name": "miro-to-lucid",
            "version": version,
            "filename_version": filename_version,
            "build_utc": timestamp,
            "source_hash_algorithm": "sha256-tree-v1",
            "source_hash_scope": "composed skill directory excluding generated/state/secrets/cache/archive files and SECURITY.md self-references",
            "source_hash": source_hash.sha256,
            "source_file_count": source_hash.file_count,
            "source_snapshot": "generated from tracked project files excluding skills/ at package time",
        }

        with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
            for path in iter_files(build_skill_dir):
                rel = path.relative_to(build_skill_dir).as_posix()
                if rel == "VERSION":
                    continue
                # Claude Desktop and Claude Code loaders expect every entry to live
                # under a single top-level folder named for the skill.
                archive.write(path, f"miro-to-lucid/{rel}")
            archive.writestr(zip_info("miro-to-lucid/VERSION"), version + "\n")
            archive.writestr(
                zip_info("miro-to-lucid/BUILD-METADATA.json"),
                json.dumps(metadata, indent=2, sort_keys=True) + "\n",
            )

    # Produce a byte-identical .skill alias for Claude Desktop / Claude Code
    # installers. The .zip remains the canonical GitHub release artifact.
    shutil.copyfile(archive_path, skill_alias_path)
    checksums_path = write_checksums(
        dist_dir,
        filename_version,
        [archive_path, skill_alias_path],
    )

    latest_zip_path = dist_dir / "latest-miro-to-lucid-zip.txt"
    latest_zip_path.write_text(str(archive_path) + os.linesep, encoding="utf-8")
    latest_skill_path = dist_dir / "latest-miro-to-lucid-skill.txt"
    latest_skill_path.write_text(str(skill_alias_path) + os.linesep, encoding="utf-8")
    print(f"Version: {version}")
    print(f"Source hash: {source_hash.sha256}")
    print(f"Files hashed: {source_hash.file_count}")
    print(f"Archive (zip):   {archive_path}")
    print(f"Archive (skill): {skill_alias_path}")
    print(f"Checksums:       {checksums_path}")
    print(f"Latest pointers: {latest_zip_path}, {latest_skill_path}")
    return archive_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a timestamped miro-to-lucid .zip (with .skill alias).")
    parser.add_argument("--skill-dir", type=Path, default=DEFAULT_SKILL_DIR)
    parser.add_argument("--dist-dir", type=Path, default=DEFAULT_DIST_DIR)
    parser.add_argument("--project-root", type=Path, default=Path("."))
    parser.add_argument("--base-version", default=BASE_VERSION)
    parser.add_argument("--timestamp", default=utc_stamp())
    parser.add_argument("--hash-only", action="store_true", help="Print the source tree hash and do not build an archive.")
    parser.add_argument("--hash-root", type=Path, help="Hash this root instead of the skill directory.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.hash_only:
        if args.hash_root is not None:
            source_hash = hash_tree(args.hash_root.resolve())
        else:
            with tempfile.TemporaryDirectory(prefix="miro-to-lucid-skill-") as temp_name:
                build_skill_dir = compose_build_skill_tree(
                    args.skill_dir.resolve(),
                    args.project_root.resolve(),
                    Path(temp_name),
                )
                source_hash = hash_tree(build_skill_dir)
        print(source_hash.sha256)
        print(f"files={source_hash.file_count}")
        return 0
    build_zip(
        args.skill_dir,
        args.dist_dir,
        args.base_version,
        args.timestamp,
        args.project_root,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
