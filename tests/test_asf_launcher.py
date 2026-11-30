from __future__ import annotations

import json
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

import pytest

from asf.launcher import LauncherError, find_project_root, requested_project_root

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run(*args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )


def asf_executable() -> str:
    scripts = Path(sysconfig.get_path("scripts"))
    candidate = scripts / "asf"
    if not candidate.exists():
        found = shutil.which("asf")
        assert found, "the asf console script is not installed"
        return found
    return str(candidate)


def make_project(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir()
    shutil.copytree(
        PROJECT_ROOT / ".adlc",
        project / ".adlc",
        ignore=shutil.ignore_patterns("evidence", "__pycache__", ".venv", ".*_cache"),
    )
    shutil.copytree(PROJECT_ROOT / ".asf", project / ".asf")
    shutil.copy2(PROJECT_ROOT / ".gitignore", project / ".gitignore")
    (project / "src").mkdir()
    (project / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    for args in (
        ("git", "init", "-b", "master"),
        ("git", "config", "user.name", "ASF Test"),
        ("git", "config", "user.email", "asf@example.invalid"),
        ("git", "add", "."),
        ("git", "commit", "-m", "base"),
        ("git", "switch", "-c", "feature/x"),
    ):
        assert run(*args, cwd=project).returncode == 0
    return project


def test_installed_asf_command_dispatches_to_project_core(tmp_path: Path) -> None:
    project = make_project(tmp_path)
    (project / "src" / "app.py").write_text("x = 2\n", encoding="utf-8")
    result = run(asf_executable(), "tier", cwd=project / "src")
    assert result.returncode == 0, result.stderr
    assessment = json.loads(result.stdout)
    # New repositories default to private (§9): no origin, no first-publish risk.
    assert assessment["tier"] == "low"
    assert assessment["changed_paths"] == ["src/app.py"]
    config = project / ".adlc" / "config.json"
    config.write_text(
        config.read_text(encoding="utf-8").replace('"private"', '"public"'),
        encoding="utf-8",
    )
    public = json.loads(run(asf_executable(), "tier", cwd=project / "src").stdout)
    # A public repository without an origin is a first publication: high risk.
    assert public["tier"] == "high"
    assert {"kind": "target", "target": "public-repository-first-publish"} in (
        public["reasons"]
    )


@pytest.mark.parametrize(
    ("command", "step"),
    [
        (("review", "record"), 2),
        (("holdout", "seal"), 3),
        (("eval",), 7),
        (("land",), 2),
        (("audit",), 4),
    ],
)
def test_unimplemented_commands_never_pass(
    tmp_path: Path, command: tuple[str, ...], step: int
) -> None:
    project = make_project(tmp_path)
    result = run(asf_executable(), *command, cwd=project)
    assert result.returncode == 3
    assert f"not implemented (step {step})" in result.stderr


def test_module_entry_point_and_explicit_project_root(tmp_path: Path) -> None:
    project = make_project(tmp_path)
    result = run(
        sys.executable,
        "-m",
        "asf",
        "--project-root",
        str(project),
        "tier",
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["tier"] in {"low", "high"}


def test_missing_core_is_an_error(tmp_path: Path) -> None:
    result = run(
        asf_executable(), "--project-root", str(tmp_path), "tier", cwd=tmp_path
    )
    assert result.returncode == 2
    assert "no ASF core" in result.stderr


def test_project_root_resolution(tmp_path: Path) -> None:
    assert requested_project_root(["--project-root", "x", "tier"]) == "x"
    assert requested_project_root(["--project-root=y"]) == "y"
    assert requested_project_root(["tier"]) is None
    with pytest.raises(LauncherError):
        requested_project_root(["--project-root", "a", "--project-root=b"])
    assert find_project_root(["--project-root", str(tmp_path)]) == tmp_path.resolve()
