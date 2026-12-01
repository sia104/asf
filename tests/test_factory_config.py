"""Factory-repository-specific checks (not installed into consuming projects)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / ".adlc"))

from constitution import article_digests, load_constitution  # noqa: E402
from external_skills import LOCK_FILE, lock_issues  # noqa: E402
from risk import (  # noqa: E402
    DEFAULT_WORKFLOW,
    HIGH,
    LOW,
    PROJECT_WORKFLOW,
    Target,
    assess,
    parse_workflow,
)

DEFAULTS = parse_workflow((PROJECT_ROOT / DEFAULT_WORKFLOW).read_text(encoding="utf-8"))
FACTORY = parse_workflow((PROJECT_ROOT / PROJECT_WORKFLOW).read_text(encoding="utf-8"))
PRIVATE = Target("master", "private", base_published=True)


def test_factory_workflow_keeps_every_default() -> None:
    for category, patterns in DEFAULTS.high_risk_paths.items():
        assert set(patterns) <= set(FACTORY.high_risk_paths.get(category, ()))
    assert set(DEFAULTS.high_risk_labels) <= set(FACTORY.high_risk_labels)
    assert set(DEFAULTS.high_risk_targets) <= set(FACTORY.high_risk_targets)


@pytest.mark.parametrize(
    ("path", "tier"),
    [
        ("tests/test_asf_launcher.py", HIGH),
        ("src/asf/launcher.py", HIGH),
        ("src/adlc_bootstrap/cli.py", HIGH),
        ("specs/asf-v1.md", HIGH),
        ("pyproject.toml", HIGH),
        ("uv.lock", HIGH),
        ("CONSTITUTION.md", HIGH),
        ("docs/notes.md", LOW),
    ],
)
def test_factory_repository_paths(path: str, tier: str) -> None:
    assert assess([path], [], PRIVATE, FACTORY).tier == tier


def test_factory_defaults_to_private_and_ships_its_constitution() -> None:
    config = json.loads((PROJECT_ROOT / ".adlc" / "config.json").read_text())
    assert config["repository_visibility"] == "private"
    # The core's inherited article digests must match the factory constitution.
    shipped = json.loads(
        (PROJECT_ROOT / ".adlc" / "defaults" / "constitution-articles.json").read_text()
    )
    factory = load_constitution(PROJECT_ROOT)
    assert shipped["version"] == factory.version
    assert shipped["articles"] == article_digests(factory)


ROLE_SKILLS = (
    "asf-clarify",
    "asf-plan",
    "asf-implement",
    "asf-debug",
    "asf-verify",
    "asf-review",
)


@pytest.mark.parametrize("name", ROLE_SKILLS)
def test_step_2_role_skills_exist_and_load_the_constitution(name: str) -> None:
    text = (PROJECT_ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
    header = text.split("---", 2)[1]
    assert f"\nname: {name}\n" in header
    assert "\ndescription: " in header
    assert "CONSTITUTION.md" in text


def test_the_factory_pins_and_licenses_its_external_skills() -> None:
    assert lock_issues(PROJECT_ROOT) == []
    lock = json.loads((PROJECT_ROOT / LOCK_FILE).read_text(encoding="utf-8"))
    impeccable = {item["name"]: item for item in lock["skills"]}["impeccable"]
    assert impeccable["repository"] == "https://github.com/pbakaus/impeccable.git"
    assert impeccable["commit"] == "89dd7ea1627fa5a68fc528212293fa9e46ee8972"
    assert impeccable["license"]["spdx"] == "Apache-2.0"
    assert impeccable["license"]["files"] == ["UPSTREAM-LICENSE", "UPSTREAM-NOTICE.md"]
