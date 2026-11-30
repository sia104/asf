"""Pinned external skills (specification §15.3).

External skills are vendored into ``skills/external/<name>/`` at an exact
upstream commit, and their licence is copied beside them. ``skills/external.lock.json``
records the repository, the 40-character commit SHA, the licence and the SHA-256
of every vendored file. A floating reference (a branch, a tag, a short SHA), a
missing licence or a vendored file that differs from the lock is a preflight
error. An update re-vendors at a new SHA, so its pull request shows the upstream
diff.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

LOCK_FILE = "skills/external.lock.json"
VENDOR_ROOT = "skills/external"
LOCK_SCHEMA = "1.0"
PINNED_COMMIT = re.compile(r"^[0-9a-f]{40}$")
SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
SPDX = re.compile(r"^[A-Za-z0-9.+-]+(?: (?:AND|OR|WITH) [A-Za-z0-9.+-]+)*$")
ENTRY_KEYS = {"name", "repository", "commit", "source_path", "license", "files"}


class ExternalSkillError(ValueError):
    """External skills cannot be vendored or verified."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
    if not isinstance(licence, dict) or not SPDX.fullmatch(str(licence.get("spdx"))):
        problems.append(f"{name}: licence must record an SPDX identifier")
    files = entry["files"]
    if not isinstance(files, dict) or not files:
        return [*problems, f"{name}: files must map vendored paths to SHA-256"]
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
    for extra in sorted(present - set(files)):
        problems.append(f"{name}: file not in the lock: {extra}")
    return problems


def load_lock(project_root: Path) -> dict[str, Any] | None:
    path = project_root / LOCK_FILE
    if not path.is_file():
        return None
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ExternalSkillError(f"{LOCK_FILE} is invalid JSON: {error.msg}") from error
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


def _git(cwd: Path, *arguments: str) -> str:
    result = subprocess.run(
        ("git", *arguments), cwd=cwd, capture_output=True, text=True, timeout=600
    )
    if result.returncode != 0:
        raise ExternalSkillError(
            f"git {arguments[0]} failed: {result.stderr.strip()[:500]}"
        )
    return result.stdout.strip()


def _regular_file_inside(checkout: Path, relative: str) -> Path:
    """``checkout/relative`` when no component is a symlink and it stays inside."""
    path = checkout
    for part in PurePosixPath(relative).parts:
        path = path / part
        if path.is_symlink():
            raise ExternalSkillError(f"upstream path is a symlink: {relative}")
    if not path.resolve().is_relative_to(checkout.resolve()):
        raise ExternalSkillError(f"upstream path leaves the checkout: {relative}")
    return path


def upstream_files(
    repository: str, commit: str, source_path: str, licence_sources: list[str]
) -> tuple[dict[str, bytes], list[str]]:
    """The exact bytes to vendor from ``repository`` at ``commit``.

    Returns the vendored-path -> content map and the vendored licence names.
    """
    if not PINNED_COMMIT.fullmatch(commit):
        raise ExternalSkillError(
            f"floating reference {commit!r}; pin an exact 40-character commit SHA"
        )
    source_path = _relative(source_path, "source path")
    sources = [_relative(item, "licence path") for item in licence_sources]
    if not sources:
        raise ExternalSkillError("a licence file is required")
    with tempfile.TemporaryDirectory(prefix="asf-vendor-") as temporary:
        checkout = Path(temporary)
        _git(checkout, "init", "-q")
        _git(checkout, "fetch", "-q", "--depth", "1", repository, commit)
        _git(checkout, "-c", "advice.detachedHead=false", "checkout", "-q", commit)
        if _git(checkout, "rev-parse", "HEAD") != commit:
            raise ExternalSkillError("the fetched commit does not match the pin")
        source = _regular_file_inside(checkout, source_path)
        if not source.is_dir():
            raise ExternalSkillError(
                f"source path not found at the commit: {source_path}"
            )
        files: dict[str, bytes] = {}
        for path in sorted(source.rglob("*")):
            if path.is_symlink():
                raise ExternalSkillError("vendored skills must not contain symlinks")
            if path.is_file():
                files[path.relative_to(source).as_posix()] = path.read_bytes()
        names = [f"UPSTREAM-{PurePosixPath(item).name}" for item in sources]
        for item, name in zip(sources, names, strict=True):
            licence = _regular_file_inside(checkout, item)
            if not licence.is_file():
                raise ExternalSkillError(f"licence not found at the commit: {item}")
            if name in files:
                raise ExternalSkillError(f"licence file name collides: {name}")
            files[name] = licence.read_bytes()
    return files, names


def vendor_skill(
    project_root: Path,
    name: str,
    repository: str,
    commit: str,
    source_path: str,
    spdx: str,
    license_paths: list[str],
) -> dict[str, Any]:
    """Vendor ``source_path`` and the licence files of ``repository`` at ``commit``.

    The first licence path is the licence; further paths (for example an Apache
    NOTICE) are copied beside it. The new tree is staged and swapped in, and the
    previous tree and lock are restored if anything fails.
    """
    if not SKILL_NAME.fullmatch(name):
        raise ExternalSkillError(f"invalid skill name: {name!r}")
    if not SPDX.fullmatch(spdx):
        raise ExternalSkillError("the licence must be an SPDX identifier")
    lock = load_lock(project_root) or {"schema_version": LOCK_SCHEMA, "skills": []}
    files, licence_names = upstream_files(
        repository, commit, source_path, license_paths
    )
    entry = {
        "name": name,
        "repository": repository,
        "commit": commit,
        "source_path": _relative(source_path, "source path"),
        "license": {
            "spdx": spdx,
            "sources": [_relative(item, "licence path") for item in license_paths],
            "files": licence_names,
        },
        "files": {
            key: hashlib.sha256(value).hexdigest() for key, value in files.items()
        },
    }
    skills = [item for item in lock["skills"] if item.get("name") != name]
    lock["skills"] = sorted([*skills, entry], key=lambda item: str(item["name"]))
    vendor_root = project_root / VENDOR_ROOT
    vendor_root.mkdir(parents=True, exist_ok=True)
    lock_path = project_root / LOCK_FILE
    staging = Path(tempfile.mkdtemp(prefix=f".{name}-staging-", dir=vendor_root.parent))
    backup = staging.with_name(staging.name.replace("staging", "previous"))
    destination = vendor_root / name
    previous_lock = lock_path.read_bytes() if lock_path.is_file() else None
    try:
        for relative, content in files.items():
            target = staging / "tree" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        (staging / "lock.json").write_text(
            json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        if destination.exists():
            destination.rename(backup)
        (staging / "tree").rename(destination)
        (staging / "lock.json").replace(lock_path)
    except BaseException:
        if backup.exists():
            if destination.exists():
                shutil.rmtree(destination)
            backup.rename(destination)
        if previous_lock is not None:
            lock_path.write_bytes(previous_lock)
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(backup, ignore_errors=True)
    return entry


def upstream_issues(project_root: Path) -> list[str]:
    """Re-fetch every pinned commit and compare the vendored bytes (network)."""
    lock = load_lock(project_root)
    problems = lock_issues(project_root)
    if lock is None or problems:
        return problems
    for entry in lock["skills"]:
        name = entry["name"]
        try:
            expected, _ = upstream_files(
                entry["repository"],
                entry["commit"],
                entry["source_path"],
                entry["license"]["sources"],
            )
        except ExternalSkillError as error:
            problems.append(f"{name}: {error}")
            continue
        directory = project_root / VENDOR_ROOT / name
        for relative in sorted(set(expected) | set(entry["files"])):
            path = directory / relative
            if relative not in expected:
                problems.append(
                    f"{name}: not in upstream {entry['commit']}: {relative}"
                )
            elif not path.is_file() or path.read_bytes() != expected[relative]:
                problems.append(f"{name}: differs from upstream: {relative}")
    return problems
