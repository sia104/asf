"""`asf init` sets a project up with its own gates (§11)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from asf.launcher import main

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def core(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        (sys.executable, ".adlc/asf_cli.py", *args),
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )


def test_init_installs_the_core_with_the_projects_gates(tmp_path: Path) -> None:
    project = tmp_path / "app"
    code = main(
        [
            "init",
            str(project),
            "--source",
            str(PROJECT_ROOT),
            "--verify",
            "tests=python3 -m unittest discover -s tests",
        ]
    )
    assert code == 0
    for relative in ("CONSTITUTION.md", "AGENTS.md", ".adlc/asf_cli.py"):
        assert (project / relative).is_file(), relative
    config = json.loads((project / ".adlc" / "config.json").read_text())
    assert config == {"base_branch": "main", "repository_visibility": "private"}
    baseline = json.loads((project / ".adlc" / "quality-gates.json").read_text())
    assert baseline["required_commands"] == ["python3 -m unittest discover -s tests"]
    assert [gate["name"] for gate in baseline["required_gates"]] == [
        "tests",
        "secrets-tree",
        "deps-osv",
        "sast-semgrep",
    ]
    workflow = (project / ".github" / "workflows" / "adlc.yml").read_text()
    assert "run: python3 -m unittest discover -s tests" in workflow

    added = core(project, "gates", "add", "lint", "ruff check .")
    assert added.returncode == 0, added.stderr
    assert "run: ruff check ." in (project / ".github/workflows/adlc.yml").read_text()
    duplicate = core(project, "gates", "add", "lint", "ruff check .")
    assert "already exists" in duplicate.stderr
    local = core(project, "gates", "add", "types", "mypy .", "--local-only")
    assert local.returncode == 0
    assert "mypy" not in (project / ".github/workflows/adlc.yml").read_text()
