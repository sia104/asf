"""Vendoring pinned external skills from the exact upstream tree (§15.3)."""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / ".adlc"))

from test_adlc import command  # noqa: E402

from external_skills import (  # noqa: E402
    LOCK_FILE,
    ExternalSkillError,
    lock_issues,
    upstream_issues,
    vendor_skill,
)


def make_upstream(tmp_path: Path) -> tuple[str, str]:
    """A local upstream repository; returns its URL and the pinned commit."""
    upstream = tmp_path / "upstream"
    (upstream / "skills" / "demo" / "reference").mkdir(parents=True)
    (upstream / "skills" / "demo" / "SKILL.md").write_text(
        "---\nname: demo\ndescription: Demo skill.\n---\n\nBody.\n", encoding="utf-8"
    )
    (upstream / "skills" / "demo" / "reference" / "a.md").write_text("A\n", "utf-8")
    tool = upstream / "skills" / "demo" / "run.sh"
    tool.write_text("#!/bin/sh\necho run\n", encoding="utf-8")
    tool.chmod(0o755)
    (upstream / "LICENSE").write_text("Apache License 2.0\n", encoding="utf-8")
    (upstream / "NOTICE").write_text("Notice.\n", encoding="utf-8")
    command("git", "init", "-b", "main", cwd=upstream)
    command("git", "config", "user.email", "up@example.invalid", cwd=upstream)
    command("git", "config", "user.name", "Upstream", cwd=upstream)
    command("git", "config", "uploadpack.allowAnySHA1InWant", "true", cwd=upstream)
    command("git", "add", ".", cwd=upstream)
    command("git", "commit", "-m", "upstream", cwd=upstream)
    commit = command("git", "rev-parse", "HEAD", cwd=upstream).stdout.strip()
    return upstream.as_uri(), commit


def vendor(project: Path, url: str, commit: str) -> dict[str, object]:
    return vendor_skill(
        project, "demo", url, commit, "skills/demo", "Apache-2.0", ["LICENSE", "NOTICE"]
    )


def test_vendoring_pins_the_commit_licence_and_every_file(tmp_path: Path) -> None:
    url, commit = make_upstream(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    entry = vendor(project, url, commit)

    assert entry["commit"] == commit
    assert entry["license"] == {
        "spdx": "Apache-2.0",
        "sources": ["LICENSE", "NOTICE"],
        "files": ["UPSTREAM-LICENSE", "UPSTREAM-NOTICE"],
    }
    vendored = project / "skills" / "external" / "demo"
    assert (vendored / "UPSTREAM-LICENSE").read_text() == "Apache License 2.0\n"
    assert entry["executable"] == ["run.sh"]
    assert (vendored / "run.sh").stat().st_mode & 0o111
    (vendored / "run.sh").chmod(0o644)
    assert lock_issues(project) == [
        "demo: vendored file mode differs from the lock: run.sh"
    ]
    (vendored / "run.sh").chmod(0o755)
    assert sorted(json.loads((project / LOCK_FILE).read_text())["skills"][0]["files"])
    assert lock_issues(project) == []


@pytest.mark.parametrize("reference", ["main", "HEAD", "v1.0", "89dd7ea"])
def test_floating_references_are_refused(tmp_path: Path, reference: str) -> None:
    url, commit = make_upstream(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    with pytest.raises(ExternalSkillError, match="floating reference"):
        vendor(project, url, reference)

    vendor(project, url, commit)
    lock_path = project / LOCK_FILE
    lock = json.loads(lock_path.read_text())
    lock["skills"][0]["commit"] = reference
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    assert any("floating reference" in item for item in lock_issues(project))


def test_lock_edits_that_drift_from_upstream_are_caught(tmp_path: Path) -> None:
    url, commit = make_upstream(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    vendor(project, url, commit)
    assert upstream_issues(project) == []
    skill = project / "skills" / "external" / "demo" / "SKILL.md"
    skill.write_text("rewritten locally\n", encoding="utf-8")
    lock_path = project / LOCK_FILE
    lock = json.loads(lock_path.read_text())
    lock["skills"][0]["files"]["SKILL.md"] = hashlib.sha256(
        skill.read_bytes()
    ).hexdigest()
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    assert lock_issues(project) == []  # the offline check trusts the lock
    assert upstream_issues(project) == ["demo: differs from upstream: SKILL.md"]


def test_upstream_symlinks_and_licence_collisions_are_refused(tmp_path: Path) -> None:
    url, commit = make_upstream(tmp_path)
    upstream = tmp_path / "upstream"
    (upstream / "linked").symlink_to(upstream / "skills" / "demo")
    (upstream / "LICENSE-LINK").symlink_to(upstream / "LICENSE")
    (upstream / "docs").mkdir()
    (upstream / "docs" / "license").write_text("other\n", encoding="utf-8")
    command("git", "add", ".", cwd=upstream)
    command("git", "commit", "-m", "links", cwd=upstream)
    linked = command("git", "rev-parse", "HEAD", cwd=upstream).stdout.strip()
    project = tmp_path / "project"
    project.mkdir()
    for source, licences, message in (
        ("linked", ["LICENSE"], "source path is not a directory"),
        ("skills/demo", ["LICENSE-LINK"], "not a regular file"),
        ("skills/demo", [".git/HEAD"], "licence not found"),
        ("skills/demo", ["LICENSE", "docs/license"], "licence file name collides"),
    ):
        with pytest.raises(ExternalSkillError, match=message):
            vendor_skill(project, "demo", url, linked, source, "MIT", licences)
    assert not (project / LOCK_FILE).exists()


def test_a_failed_update_restores_the_previous_tree_and_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url, commit = make_upstream(tmp_path)
    upstream = tmp_path / "upstream"
    (upstream / "skills" / "demo" / "SKILL.md").write_text("second\n", "utf-8")
    command("git", "commit", "-qam", "second", cwd=upstream)
    second = command("git", "rev-parse", "HEAD", cwd=upstream).stdout.strip()
    project = tmp_path / "project"
    project.mkdir()

    def fail(self: Path, target: object) -> Path:
        raise OSError("disk full")

    # A failed first install leaves neither a tree nor a lock behind.
    monkeypatch.setattr(Path, "replace", fail)
    with pytest.raises(OSError, match="disk full"):
        vendor(project, url, commit)
    monkeypatch.undo()
    assert not (project / LOCK_FILE).exists()
    assert list((project / "skills" / "external").iterdir()) == []

    vendor(project, url, commit)
    before = (project / LOCK_FILE).read_bytes()
    monkeypatch.setattr(Path, "replace", fail)
    with pytest.raises(OSError, match="disk full"):
        vendor(project, url, second)  # an update to different content
    monkeypatch.undo()
    assert (project / LOCK_FILE).read_bytes() == before
    assert lock_issues(project) == []
    assert sorted(path.name for path in (project / "skills").iterdir()) == [
        "external",
        "external.lock.json",
    ]


def test_root_skills_and_directory_collisions(tmp_path: Path) -> None:
    root = tmp_path / "root-skill"
    (root / "UPSTREAM-NOTICE").mkdir(parents=True)
    (root / "SKILL.md").write_text("---\nname: r\ndescription: R.\n---\n", "utf-8")
    (root / "UPSTREAM-NOTICE" / "notes.md").write_text("n\n", encoding="utf-8")
    (root / "LICENSE").write_text("MIT\n", encoding="utf-8")
    (root / "NOTICE").write_text("n\n", encoding="utf-8")
    command("git", "init", "-q", "-b", "main", cwd=root)
    command("git", "config", "user.email", "up@example.invalid", cwd=root)
    command("git", "config", "user.name", "Upstream", cwd=root)
    command("git", "config", "uploadpack.allowAnySHA1InWant", "true", cwd=root)
    command("git", "add", ".", cwd=root)
    command("git", "commit", "-qm", "root", cwd=root)
    commit = command("git", "rev-parse", "HEAD", cwd=root).stdout.strip()
    project = tmp_path / "project"
    project.mkdir()
    with pytest.raises(ExternalSkillError, match="licence file name collides"):
        vendor_skill(project, "r", root.as_uri(), commit, ".", "MIT", ["NOTICE"])
    entry = vendor_skill(project, "r", root.as_uri(), commit, ".", "MIT", ["LICENSE"])
    assert "SKILL.md" in entry["files"]  # type: ignore[operator]
    assert lock_issues(project) == []


def test_an_interrupt_right_after_the_swap_restores_the_previous_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url, commit = make_upstream(tmp_path)
    upstream = tmp_path / "upstream"
    (upstream / "skills" / "demo" / "SKILL.md").write_text("second\n", "utf-8")
    command("git", "commit", "-qam", "second", cwd=upstream)
    second = command("git", "rev-parse", "HEAD", cwd=upstream).stdout.strip()
    project = tmp_path / "project"
    project.mkdir()
    vendor(project, url, commit)
    before = (project / LOCK_FILE).read_bytes()
    original_rename = Path.rename

    def rename_then_interrupt(self: Path, target: Path) -> Path:
        result = original_rename(self, target)
        if self.name == "tree":
            raise KeyboardInterrupt  # after the new tree is in place
        return result

    monkeypatch.setattr(Path, "rename", rename_then_interrupt)
    with pytest.raises(KeyboardInterrupt):
        vendor(project, url, second)
    monkeypatch.undo()
    assert (project / LOCK_FILE).read_bytes() == before
    assert lock_issues(project) == []


def test_a_fresh_checkout_with_autocrlf_still_verifies(tmp_path: Path) -> None:
    url, commit = make_upstream(tmp_path)
    upstream = tmp_path / "upstream"
    (upstream / "skills" / "demo" / "crlf.txt").write_bytes(b"a\r\nb\n")
    command("git", "add", ".", cwd=upstream)
    command("git", "commit", "-qm", "mixed endings", cwd=upstream)
    mixed = command("git", "rev-parse", "HEAD", cwd=upstream).stdout.strip()
    project = tmp_path / "project"
    project.mkdir()
    vendor(project, url, mixed)
    shutil.copy2(PROJECT_ROOT / ".gitattributes", project / ".gitattributes")
    command("git", "init", "-q", "-b", "master", cwd=project)
    command("git", "config", "user.email", "p@example.invalid", cwd=project)
    command("git", "config", "user.name", "Project", cwd=project)
    command("git", "add", ".", cwd=project)
    command("git", "commit", "-qm", "vendor", cwd=project)
    clone = tmp_path / "clone"
    command(
        "git",
        "clone",
        "-q",
        "-c",
        "core.autocrlf=true",
        str(project),
        str(clone),
        cwd=tmp_path,
    )
    assert lock_issues(clone) == []
