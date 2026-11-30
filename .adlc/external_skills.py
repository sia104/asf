"""Pinned external skills (specification §15.3).

External skills are vendored into ``skills/external/<name>/`` at an exact
upstream commit, and their licence is copied beside them. ``skills/external.lock.json``
records the repository, the 40-character commit SHA, the licence, the SHA-256
of every vendored file and which files are executable. A floating reference (a
branch, a tag, a short SHA), a missing licence or a vendored file that differs
from the lock is a preflight error. Vendoring (``asf skills vendor``) reads the
exact blobs and modes from the pinned Git tree; an update re-vendors at a new
SHA, so its pull request shows the upstream diff.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

LOCK_FILE = "skills/external.lock.json"
VENDOR_ROOT = "skills/external"
LOCK_SCHEMA = "1.0"
PINNED_COMMIT = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
SPDX = re.compile(r"^[A-Za-z0-9.+-]+(?: (?:AND|OR|WITH) [A-Za-z0-9.+-]+)*$")
ENTRY_KEYS = {
    "name",
    "repository",
    "commit",
    "source_path",
    "license",
    "files",
    "executable",
}


class ExternalSkillError(ValueError):
    """External skills cannot be vendored or verified."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _executable(path: Path) -> bool:
    return bool(path.stat().st_mode & 0o111)


def _relative(value: object, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise ExternalSkillError(f"{label} must be a non-empty relative path")
    pure = PurePosixPath(value)
    if pure.is_absolute() or ".." in pure.parts or "\\" in value:
        raise ExternalSkillError(f"{label} must be a relative path: {value!r}")
    return pure.as_posix()


def _entry_issues(project_root: Path, entry: object, index: int) -> list[str]:
    label = f"{LOCK_FILE} skills[{index}]"
    if not isinstance(entry, dict) or set(entry) != ENTRY_KEYS:
        return [f"{label} must have exactly: {', '.join(sorted(ENTRY_KEYS))}"]
    name = entry["name"]
    if not isinstance(name, str) or not SKILL_NAME.fullmatch(name):
        return [f"{label}.name is invalid"]
    problems: list[str] = []
    commit = entry["commit"]
    if not isinstance(commit, str) or not PINNED_COMMIT.fullmatch(commit):
        problems.append(
            f"{name}: floating reference {commit!r}; pin an exact 40-character "
            "commit SHA"
        )
    if not isinstance(entry["repository"], str) or not entry["repository"]:
        problems.append(f"{name}: repository is missing")
    licence = entry["license"]
    spdx = licence.get("spdx") if isinstance(licence, dict) else None
    if not isinstance(spdx, str) or not SPDX.fullmatch(spdx):
        problems.append(f"{name}: licence must record an SPDX identifier")
    files = entry["files"]
    if (
        not isinstance(files, dict)
        or not files
        or not all(
            isinstance(value, str) and SHA256.fullmatch(value)
            for value in files.values()
        )
    ):
        return [*problems, f"{name}: files must map vendored paths to SHA-256"]
    executable = entry["executable"]
    if not isinstance(executable, list) or not set(executable) <= set(files):
        return [*problems, f"{name}: executable must list vendored files"]
    licence_files = licence.get("files") if isinstance(licence, dict) else None
    if (
        not isinstance(licence_files, list)
        or not licence_files
        or not all(isinstance(item, str) for item in licence_files)
        or len(set(licence_files)) != len(licence_files)
        or not set(licence_files) <= set(files)
        or not isinstance(licence.get("sources"), list)
    ):
        problems.append(f"{name}: the licence files must be vendored and locked")
    directory = project_root / VENDOR_ROOT / name
    present = (
        {
            path.relative_to(directory).as_posix()
            for path in directory.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        if directory.is_dir()
        else set()
    )
    for relative, digest in sorted(files.items()):
        path = directory / relative
        if relative not in present or path.is_symlink():
            problems.append(f"{name}: vendored file missing: {relative}")
        elif _sha256(path) != digest:
            problems.append(f"{name}: vendored file differs from the lock: {relative}")
        elif _executable(path) != (relative in executable):
            problems.append(
                f"{name}: vendored file mode differs from the lock: {relative}"
            )
    for extra in sorted(present - set(files)):
        problems.append(f"{name}: file not in the lock: {extra}")
    return problems


def load_lock(project_root: Path) -> dict[str, Any] | None:
    path = project_root / LOCK_FILE
    if not path.is_file():
        return None
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ExternalSkillError(
            f"{LOCK_FILE} cannot be read as JSON: {error}"
        ) from error
    if (
        not isinstance(lock, dict)
        or lock.get("schema_version") != LOCK_SCHEMA
        or not isinstance(lock.get("skills"), list)
    ):
        raise ExternalSkillError(
            f"{LOCK_FILE} must be schema {LOCK_SCHEMA} with skills"
        )
    return lock


def lock_issues(project_root: Path) -> list[str]:
    """Every way the vendored external skills differ from a pinned, licensed lock."""
    try:
        lock = load_lock(project_root)
    except ExternalSkillError as error:
        return [str(error)]
    vendor_root = project_root / VENDOR_ROOT
    if lock is None:
        if vendor_root.is_dir() and any(vendor_root.iterdir()):
            return [f"{VENDOR_ROOT}/ exists without {LOCK_FILE}"]
        return []
    problems: list[str] = []
    names: list[str] = []
    for index, entry in enumerate(lock["skills"]):
        problems.extend(_entry_issues(project_root, entry, index))
        if isinstance(entry, dict):
            names.append(str(entry.get("name")))
    if len(set(names)) != len(names):
        problems.append(f"{LOCK_FILE} lists a skill more than once")
    if vendor_root.is_dir():
        for child in sorted(vendor_root.iterdir()):
            if child.name not in names:
                problems.append(f"{VENDOR_ROOT}/{child.name} is not in the lock")
    return problems
