from __future__ import annotations

import json
import subprocess
from pathlib import Path
from zipfile import ZipFile

from scripts.build_skill_zip import build_zip, hash_tree


def _write(path: Path, content: str = "content\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_build_zip_composes_clean_source_snapshot_and_skill_alias(tmp_path):
    project_root = tmp_path / "project"
    skill_dir = project_root / "skills" / "miro-to-lucid"
    dist_dir = project_root / "dist"

    _write(skill_dir / "SKILL.md", "---\nname: miro-to-lucid\ndescription: test\n---\n")
    _write(skill_dir / "SECURITY.md", "skill security disposition\n")
    _write(skill_dir / "references" / "source" / "stale.txt", "stale snapshot\n")
    _write(project_root / "README.md", "root readme\n")
    _write(project_root / "SECURITY.md", "root security\n")
    _write(project_root / "docs" / "install.md", "install docs\n")
    _write(project_root / ".github" / "workflows" / "ci.yml", "name: ci\n")
    _write(project_root / ".env", "SECRET=value\n")
    _write(project_root / ".migration-runs" / "run.json", "{}\n")
    _write(project_root / ".claude" / "scratch.md", "local worktree notes\n")
    _write(project_root / "skills" / "other-skill" / "SKILL.md", "recursive risk\n")

    archive_path = build_zip(
        skill_dir,
        dist_dir,
        "1.0.0",
        "2026-05-20T20:30:00Z",
        project_root,
    )
    skill_alias_path = archive_path.with_suffix(".skill")

    assert archive_path.exists()
    assert skill_alias_path.exists()
    assert archive_path.read_bytes() == skill_alias_path.read_bytes()
    checksums_path = archive_path.with_name("miro-to-lucid-1.0.0-2026-05-20T20-30-00Z.SHA256SUMS")
    assert checksums_path.exists()
    assert (dist_dir / "latest-miro-to-lucid-zip.txt").read_text(encoding="utf-8").strip() == str(
        archive_path
    )
    assert (
        dist_dir / "latest-miro-to-lucid-skill.txt"
    ).read_text(encoding="utf-8").strip() == str(skill_alias_path)
    assert (
        dist_dir / "latest-miro-to-lucid-checksums.txt"
    ).read_text(encoding="utf-8").strip() == str(checksums_path)
    checksums = checksums_path.read_text(encoding="utf-8")
    assert f"  {archive_path.name}" in checksums
    assert f"  {skill_alias_path.name}" in checksums
    subprocess.run(
        ["shasum", "-a", "256", "-c", checksums_path.name],
        cwd=dist_dir,
        check=True,
        capture_output=True,
        text=True,
    )

    with ZipFile(archive_path) as archive:
        names = set(archive.namelist())
        metadata = json.loads(archive.read("miro-to-lucid/BUILD-METADATA.json"))

    assert "miro-to-lucid/SKILL.md" in names
    assert "miro-to-lucid/SECURITY.md" in names
    assert "miro-to-lucid/references/source/README.md" in names
    assert "miro-to-lucid/references/source/SECURITY.md" in names
    assert "miro-to-lucid/references/source/docs/install.md" in names
    assert "miro-to-lucid/references/source/.github/workflows/ci.yml" in names
    assert "miro-to-lucid/references/source/stale.txt" not in names
    assert not any(name.startswith("miro-to-lucid/references/source/skills/") for name in names)
    assert not any(name.startswith("miro-to-lucid/references/source/.env") for name in names)
    assert not any(name.startswith("miro-to-lucid/references/source/.migration-runs/") for name in names)
    assert not any(name.startswith("miro-to-lucid/references/source/.claude/") for name in names)
    assert metadata["source_snapshot"] == (
        "generated from tracked project files excluding skills/ at package time"
    )
    assert metadata["source_hash_scope"].startswith("composed skill directory")


def test_hash_tree_excludes_security_md_from_source_hash(tmp_path):
    root = tmp_path / "source"
    _write(root / "SKILL.md", "skill body\n")
    _write(root / "SECURITY.md", "first review\n")

    first = hash_tree(root)
    _write(root / "SECURITY.md", "second review\n")
    second = hash_tree(root)
    _write(root / "SKILL.md", "changed skill body\n")
    third = hash_tree(root)

    assert second == first
    assert third != first
