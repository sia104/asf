"""Pinned external skills (specification §15.3)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / ".adlc"))

from test_adlc import asf, command, create_run, make_repository  # noqa: E402

from external_skills import (  # noqa: E402
    LOCK_FILE,
    ExternalSkillError,
    lock_issues,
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


def test_drift_from_the_lock_is_reported(tmp_path: Path) -> None:
    url, commit = make_upstream(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    vendor(project, url, commit)
    vendored = project / "skills" / "external" / "demo"

    (vendored / "SKILL.md").write_text("tampered\n", encoding="utf-8")
    (vendored / "extra.md").write_text("unlocked\n", encoding="utf-8")
    (vendored / "reference" / "a.md").unlink()
    (project / "skills" / "external" / "stray").mkdir()
    issues = lock_issues(project)
    assert "demo: vendored file differs from the lock: SKILL.md" in issues
    assert "demo: file not in the lock: extra.md" in issues
    assert "demo: vendored file missing: reference/a.md" in issues
    assert "skills/external/stray is not in the lock" in issues


def test_licence_must_be_recorded_and_vendored(tmp_path: Path) -> None:
    url, commit = make_upstream(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    vendor(project, url, commit)
    lock_path = project / LOCK_FILE
    lock = json.loads(lock_path.read_text())
    lock["skills"][0]["license"] = {"spdx": "", "sources": [], "files": []}
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    issues = lock_issues(project)
    assert "demo: licence must record an SPDX identifier" in issues
    assert "demo: the licence files must be vendored and locked" in issues


def test_vendored_skills_without_a_lock_are_reported(tmp_path: Path) -> None:
    (tmp_path / "skills" / "external" / "demo").mkdir(parents=True)
    assert lock_issues(tmp_path) == [f"skills/external/ exists without {LOCK_FILE}"]
    (tmp_path / LOCK_FILE).write_text("{not json", encoding="utf-8")
    assert "invalid JSON" in lock_issues(tmp_path)[0]


def test_unpinned_external_skill_is_a_hard_preflight_error(tmp_path: Path) -> None:
    url, commit = make_upstream(tmp_path)
    repo = make_repository(tmp_path)
    run_id = create_run(repo, tmp_path)
    command("git", "switch", "-c", "feature/skills", cwd=repo)
    vendor(repo, url, commit)
    assert asf(repo, "skills", "verify").returncode == 0
    assert asf(repo, "gate", "run", run_id).returncode == 0

    lock_path = repo / LOCK_FILE
    lock = json.loads(lock_path.read_text())
    lock["skills"][0]["commit"] = "main"
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    verify = asf(repo, "skills", "verify", check=False)
    assert verify.returncode == 1
    assert "floating reference 'main'" in verify.stderr
    blocked = asf(repo, "gate", "run", run_id, check=False)
    assert blocked.returncode == 2
    assert "external skill: demo: floating reference" in blocked.stderr
