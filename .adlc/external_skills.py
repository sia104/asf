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
import subprocess
from collections.abc import Sequence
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
    # Git records a file as executable (100755) when its owner may execute it.
    return bool(path.stat().st_mode & 0o100)


def _relative(value: object, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise ExternalSkillError(f"{label} must be a non-empty relative path")
    pure = PurePosixPath(value)
    if pure.is_absolute() or ".." in pure.parts or "\\" in value:
        raise ExternalSkillError(f"{label} must be a relative path: {value!r}")
    return pure.as_posix()


def licence_name(source: str) -> str:
    """The vendored name of an upstream licence file."""
    return f"UPSTREAM-{PurePosixPath(source).name}"


def _licence_matches(licence: object, files: dict[str, Any]) -> bool:
    """Licence sources are non-empty and each maps to its locked UPSTREAM-* copy."""
    if not isinstance(licence, dict):
        return False
    sources, names = licence.get("sources"), licence.get("files")
    return (
        isinstance(sources, list)
        and isinstance(names, list)
        and bool(sources)
        and all(isinstance(item, str) and item for item in sources)
        and names == [licence_name(item) for item in sources]
        and len(set(names)) == len(names)
        and set(names) <= set(files)
    )


def _static_issues(entry: object, label: str) -> tuple[str | None, list[str]]:
    """Checks that need only the lock entry: pin, licence, file map, SKILL.md."""
    if not isinstance(entry, dict) or set(entry) != ENTRY_KEYS:
        return None, [f"{label} must have exactly: {', '.join(sorted(ENTRY_KEYS))}"]
    name = entry["name"]
    if not isinstance(name, str) or not SKILL_NAME.fullmatch(name):
        return None, [f"{label}.name is invalid"]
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
        return None, [*problems, f"{name}: files must map vendored paths to SHA-256"]
    executable = entry["executable"]
    if (
        not isinstance(executable, list)
        or not all(isinstance(item, str) for item in executable)
        or not set(executable) <= set(files)
    ):
        return None, [*problems, f"{name}: executable must list vendored files"]
    if not _licence_matches(licence, files):
        problems.append(f"{name}: the licence files must be vendored and locked")
    if "SKILL.md" not in files:
        problems.append(f"{name}: SKILL.md must be vendored and locked")
    return name, problems


def _entry_issues(project_root: Path, entry: object, index: int) -> list[str]:
    name, problems = _static_issues(entry, f"{LOCK_FILE} skills[{index}]")
    if name is None or not isinstance(entry, dict):
        return problems
    files, executable = entry["files"], entry["executable"]
    directory = project_root / VENDOR_ROOT / name
    if directory.is_symlink():
        return [*problems, f"{name}: {VENDOR_ROOT}/{name} must not be a symlink"]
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
            continue
        try:
            same, mode_ok = (
                _sha256(path) == digest,
                _executable(path) == (relative in executable),
            )
        except OSError as error:
            problems.append(f"{name}: vendored file unreadable: {relative} ({error})")
            continue
        if not same:
            problems.append(f"{name}: vendored file differs from the lock: {relative}")
        elif not mode_ok:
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


def _base_pins(project_root: Path, ref: str) -> set[str] | None:
    """Skill names pinned at ``ref``; ``None`` only if the ref has no lock."""
    listing = subprocess.run(
        ("git", "ls-tree", "-z", ref, "--", LOCK_FILE),
        cwd=project_root,
        capture_output=True,
        timeout=30,
        check=False,
    )
    if listing.returncode != 0:
        raise ExternalSkillError(f"cannot read the tree of {ref}")
    if not listing.stdout:
        return None
    shown = subprocess.run(
        ("git", "show", f"{ref}:{LOCK_FILE}"),
        cwd=project_root,
        capture_output=True,
        timeout=30,
        check=False,
    )
    try:
        skills = json.loads(shown.stdout.decode("utf-8"))["skills"]
        return {str(item["name"]) for item in skills}
    except (UnicodeDecodeError, ValueError, KeyError, TypeError) as error:
        raise ExternalSkillError(f"cannot read {ref}:{LOCK_FILE}") from error


def lock_issues(project_root: Path, refs: Sequence[str] = ()) -> list[str]:
    """Every way the vendored external skills differ from a pinned, licensed lock.

    With base ``refs``, a skill pinned on a base that is no longer pinned here
    is also reported: removing a pin needs human approval on the base branch.
    """
    for relative in ("skills", VENDOR_ROOT, LOCK_FILE):
        if (project_root / relative).is_symlink():
            return [f"{relative} must not be a symlink"]
    problems: list[str] = []
    try:
        lock = load_lock(project_root)
        pinned = {
            str(item.get("name"))
            for item in (lock or {}).get("skills", [])
            if isinstance(item, dict)
        }
        for ref in refs:
            removed = sorted((_base_pins(project_root, ref) or set()) - pinned)
            problems.extend(f"pin {item} of {ref} was removed" for item in removed)
        problems.extend(_committed_lock_issues(project_root))
    except (ExternalSkillError, OSError) as error:
        return [str(error)]
    if problems:
        return problems
    try:
        return _tree_issues(project_root, lock)
    except OSError as error:
        return [f"{VENDOR_ROOT} cannot be read: {error}"]


def _committed_lock_issues(project_root: Path) -> list[str]:
    """Pin and licence checks on the staged and committed lock as well.

    The working tree may hide what the next commit (index) or the current
    commit (HEAD) records, so their locks must also be pinned and licensed.
    """
    problems: list[str] = []
    for label, spec in (
        ("staged", f":{LOCK_FILE}"),
        ("committed", f"HEAD:{LOCK_FILE}"),
    ):
        shown = subprocess.run(
            ("git", "show", spec),
            cwd=project_root,
            capture_output=True,
            timeout=30,
            check=False,
        )
        if shown.returncode != 0:
            continue  # not in the index or HEAD (or no repository)
        try:
            skills = json.loads(shown.stdout.decode("utf-8"))["skills"]
            if not isinstance(skills, list):
                raise TypeError("skills is not a list")
        except (UnicodeDecodeError, ValueError, KeyError, TypeError) as error:
            problems.append(f"the {label} {LOCK_FILE} cannot be read: {error}")
            continue
        for index, entry in enumerate(skills):
            _, found = _static_issues(entry, f"{label} {LOCK_FILE} skills[{index}]")
            problems.extend(f"{label} lock: {item}" for item in found)
    return problems


def _tree_issues(project_root: Path, lock: dict[str, Any] | None) -> list[str]:
    vendor_root = project_root / VENDOR_ROOT
    problems: list[str] = []
    if lock is None:
        if vendor_root.is_dir() and any(vendor_root.iterdir()):
            return [f"{VENDOR_ROOT}/ exists without {LOCK_FILE}"]
        return []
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
