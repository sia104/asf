"""Generating and installing ASF skills for Claude Code and Codex (§5, §15.2)."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from asf.skills_install import MARKER, InstallError, discover, install, main

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ROLE_SKILLS = {
    "asf-clarify",
    "asf-plan",
    "asf-implement",
    "asf-debug",
    "asf-verify",
    "asf-review",
    "asf-build",  # the Build mode skill
    "asf-test-author",
    "asf-evaluate",
    "asf-threat-model",
    "asf-security-review",
    "asf-release",
    "asf-maintain",
    "asf-lab",
}


def factory_copy(tmp_path: Path) -> Path:
    """A copy of the factory's skills plus one locked external skill, ``demo``."""
    root = tmp_path / "factory"
    shutil.copytree(PROJECT_ROOT / "skills", root / "skills")
    shutil.copytree(
        PROJECT_ROOT / ".adlc",
        root / ".adlc",
        ignore=shutil.ignore_patterns("evidence", "__pycache__", ".venv", ".*_cache"),
    )
    vendored = {
        "SKILL.md": b"---\nname: demo\ndescription: Demo.\n---\n",
        "UPSTREAM-LICENSE": b"MIT\n",
    }
    for name, content in vendored.items():
        path = root / "skills" / "external" / "demo" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    entry = {
        "name": "demo",
        "repository": "https://example.invalid/demo.git",
        "commit": "0" * 40,
        "source_path": "demo",
        "license": {
            "spdx": "MIT",
            "sources": ["LICENSE"],
            "files": ["UPSTREAM-LICENSE"],
        },
        "files": {k: hashlib.sha256(v).hexdigest() for k, v in vendored.items()},
        "executable": [],
    }
    lock_path = root / "skills" / "external.lock.json"
    lock = (
        json.loads(lock_path.read_text(encoding="utf-8"))
        if lock_path.is_file()
        else {"schema_version": "1.0", "skills": []}
    )
    lock["skills"].append(entry)
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    return root


def test_the_step_2_role_skills_are_discovered(tmp_path: Path) -> None:
    skills = {skill.name: skill for skill in discover(PROJECT_ROOT)}
    assert {name for name, skill in skills.items() if not skill.external} == ROLE_SKILLS
    external = {
        skill.name for skill in discover(factory_copy(tmp_path)) if skill.external
    }
    assert "demo" in external
    for name in ROLE_SKILLS:
        text = (PROJECT_ROOT / "skills" / name / "SKILL.md").read_text()
        assert "CONSTITUTION.md" in text, name


def test_install_copies_globally_and_links_for_claude_and_repositories(
    tmp_path: Path,
) -> None:
    home, project = tmp_path / "home", tmp_path / "repo"
    project.mkdir()
    factory = factory_copy(tmp_path)
    install(factory, home, [project])
    for name in (*ROLE_SKILLS, "demo"):
        copy = home / ".agents" / "skills" / name
        assert (copy / "SKILL.md").is_file() and (copy / MARKER).is_file()
        for link in (
            home / ".claude" / "skills" / name,
            project / ".agents" / "skills" / name,
            project / ".claude" / "skills" / name,
        ):
            assert link.is_symlink() and link.resolve() == copy.resolve()
    # Reinstalling replaces only what ASF manages.
    install(factory, home, [project])
    assert (
        main(
            [
                "--factory-root",
                str(factory),
                "install",
                "--home",
                str(home),
                "--project",
                str(project),
            ]
        )
        == 0
    )


def test_an_interrupted_reinstall_keeps_the_previous_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "home"
    install(PROJECT_ROOT, home)
    original_rename = Path.rename

    def interrupt(self: Path, target: Path) -> Path:
        if self.name != "previous" and Path(target).name == "asf-plan":
            raise KeyboardInterrupt
        return original_rename(self, target)

    monkeypatch.setattr(Path, "rename", interrupt)
    with pytest.raises(KeyboardInterrupt):
        install(PROJECT_ROOT, home)
    monkeypatch.undo()
    assert (home / ".agents" / "skills" / "asf-plan" / "SKILL.md").is_file()


def test_unmanaged_skills_and_links_are_never_overwritten(tmp_path: Path) -> None:
    home = tmp_path / "home"
    own = home / ".agents" / "skills" / "asf-plan"
    own.mkdir(parents=True)
    (own / "SKILL.md").write_text("mine\n", encoding="utf-8")
    with pytest.raises(InstallError, match="not managed by ASF"):
        install(PROJECT_ROOT, home)
    assert (own / "SKILL.md").read_text() == "mine\n"
    # The refusal happened before anything was installed.
    assert sorted(path.name for path in own.parent.iterdir()) == ["asf-plan"]

    shutil.rmtree(own)
    elsewhere = home / ".claude" / "skills" / "asf-plan"
    elsewhere.parent.mkdir(parents=True)
    elsewhere.symlink_to(tmp_path)
    with pytest.raises(InstallError, match="does not link to"):
        install(PROJECT_ROOT, home)
    # A link to another skill in the global directory is the user's alias.
    elsewhere.unlink()
    elsewhere.symlink_to(home / ".agents" / "skills" / "my-plan")
    with pytest.raises(InstallError, match="does not link to"):
        install(PROJECT_ROOT, home)


def test_invalid_skills_and_unverified_external_skills_are_refused(
    tmp_path: Path,
) -> None:
    root = factory_copy(tmp_path)
    skill = root / "skills" / "asf-plan" / "SKILL.md"
    skill.write_text(skill.read_text().replace("name: asf-plan", "name: other"))
    with pytest.raises(InstallError, match="name must equal the directory name"):
        discover(root)
    skill.write_text(skill.read_text().replace("name: other", "name: asf-plan"))
    assert discover(root)
    original = skill.read_text()
    for description in ('""', "[]", "''", "|"):
        skill.write_text(
            original.replace(
                original.split("description:", 1)[1].split("\n", 1)[0],
                f" {description}",
            )
        )
        with pytest.raises(InstallError, match="description|plain strings"):
            discover(root)
    skill.write_text(original)

    vendored = root / "skills" / "external" / "demo" / "SKILL.md"
    vendored.write_text("tampered\n", encoding="utf-8")
    with pytest.raises(InstallError, match="external skills do not verify"):
        discover(root)
    assert main(["--factory-root", str(root), "check"]) == 2


def test_hostile_layouts_and_typed_front_matter_are_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = factory_copy(tmp_path)
    skill = root / "skills" / "asf-plan" / "SKILL.md"
    original = skill.read_text()
    line = original.split("description:", 1)[1].split("\n", 1)[0]
    for typed in ("false", "null", "123", "a: b"):
        skill.write_text(original.replace(line, f" {typed}"))
        with pytest.raises(InstallError, match="plain strings"):
            discover(root)
    skill.write_text(original)
    outside = tmp_path / "outside-skill"
    shutil.copytree(root / "skills" / "asf-plan", outside)
    (root / "skills" / "asf-linked").symlink_to(outside, target_is_directory=True)
    with pytest.raises(InstallError, match="must not be a symlink"):
        discover(root)
    (root / "skills" / "asf-linked").unlink()

    # An interrupt right after the old copy moves aside keeps that copy.
    home = tmp_path / "home"
    install(root, home)
    original_rename = Path.rename

    def interrupt(self: Path, target: Path) -> Path:
        result = original_rename(self, target)
        if Path(target).name == "previous":
            raise KeyboardInterrupt
        return result

    monkeypatch.setattr(Path, "rename", interrupt)
    with pytest.raises(KeyboardInterrupt):
        install(root, home)
    monkeypatch.undo()
    assert (home / ".agents" / "skills" / "asf-clarify" / "SKILL.md").is_file()

    # An alias of another skill, and a file where a directory must be, are refused.
    alias = home / ".agents" / "skills" / "my-plan"
    alias.symlink_to(home / ".agents" / "skills" / "asf-plan")
    claude = home / ".claude" / "skills" / "asf-plan"
    claude.unlink()
    claude.symlink_to(alias)
    with pytest.raises(InstallError, match="does not link to"):
        install(root, home)
    project = tmp_path / "repo"
    project.mkdir()
    (project / ".claude").write_text("a file\n", encoding="utf-8")
    claude.unlink()
    with pytest.raises(InstallError, match="is not a directory"):
        install(root, home, [project])
    assert not (project / ".agents").exists()  # nothing installed


def test_project_links_stay_out_of_git(tmp_path: Path) -> None:
    project = tmp_path / "repo"
    project.mkdir()
    subprocess.run(("git", "init", "-q", "-b", "master"), cwd=project, check=True)
    install(factory_copy(tmp_path), tmp_path / "home", [project])
    status = subprocess.run(
        ("git", "status", "--porcelain"), cwd=project, capture_output=True, text=True
    )
    assert status.stdout == ""


def test_factory_root_works_before_or_after_the_subcommand(
    capsys: pytest.CaptureFixture[str],
) -> None:
    for argv in (
        ["--factory-root", str(PROJECT_ROOT), "check"],
        ["check", "--factory-root", str(PROJECT_ROOT)],
    ):
        assert main(argv) == 0
        assert "ok asf-build" in capsys.readouterr().out
