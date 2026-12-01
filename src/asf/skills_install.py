"""Generate and install ASF skills for Claude Code and Codex (specification §5).

Skills are authored once in the factory's ``skills/`` directory. Role skills
live in ``skills/<name>/``; pinned external skills are vendored in
``skills/external/<name>/`` and must verify against their lock before anything
is installed. Installation is:

* global: a copy in ``<home>/.agents/skills/<name>/`` (read by Codex and other
  agents), and a link ``<home>/.claude/skills/<name>`` to it for Claude Code;
* per repository: links ``<repo>/.agents/skills/<name>`` and
  ``<repo>/.claude/skills/<name>`` to the global copy.

Only ASF-managed entries are replaced: a copy carries a marker file, and a link
must already point into the global skills directory. Anything else is refused.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

MARKER = ".asf-installed.json"
SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
MAX_DESCRIPTION = 1024
# Plain scalars YAML reads as something other than a string.
TYPED_SCALAR = re.compile(
    r"(?i)~|null|true|false|yes|no|on|off|[-+]?(?:\d[\d_]*(?:\.\d*)?|\.\d+)(?:e[-+]?\d+)?"
    r"|0x[0-9a-f]+|0o[0-7]+|[-+]?\.inf|\.nan"
)


class InstallError(RuntimeError):
    """Skills cannot be generated or installed safely."""


@dataclass(frozen=True)
class Skill:
    name: str
    source: Path
    external: bool


def _frontmatter(text: str, source: Path) -> dict[str, str]:
    lines = text.split("\n")
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise InstallError(f"{source}: SKILL.md must start with a '---' front matter")
    fields: dict[str, str] = {}
    for line in lines[1 : lines.index("---", 1)]:
        key, separator, value = line.partition(":")
        if separator and not line.startswith((" ", "\t")):
            fields[key.strip()] = _scalar(value.strip(), source)
    return fields


def _scalar(value: str, source: Path) -> str:
    """A plain or quoted YAML string scalar; anything else is rejected."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1].strip()
    if (
        value[:1] in ("[", "{", "|", ">", "&", "*", "!", "@", "`", "%", "#")
        or ": " in value
        or " #" in value
        or TYPED_SCALAR.fullmatch(value)
    ):
        raise InstallError(
            f"{source}: front matter values must be plain strings (quote this one)"
        )
    return value


def validate_skill(directory: Path) -> None:
    if directory.is_symlink():
        raise InstallError(f"{directory}: a skill directory must not be a symlink")
    path = directory / "SKILL.md"
    if not path.is_file() or path.is_symlink():
        raise InstallError(f"{directory}: missing SKILL.md")
    fields = _frontmatter(path.read_text(encoding="utf-8"), path)
    if fields.get("name") != directory.name or not SKILL_NAME.fullmatch(directory.name):
        raise InstallError(f"{path}: name must equal the directory name")
    description = fields.get("description", "")
    if not description or len(description) > MAX_DESCRIPTION:
        raise InstallError(
            f"{path}: description must be 1-{MAX_DESCRIPTION} characters"
        )
    for item in directory.rglob("*"):
        if item.is_symlink():
            raise InstallError(f"{item}: skills must not contain symlinks")


def _external_lock_issues(factory_root: Path) -> list[str]:
    module_path = factory_root / ".adlc" / "external_skills.py"
    spec = importlib.util.spec_from_file_location("asf_external_skills", module_path)
    if spec is None or spec.loader is None:
        raise InstallError(f"cannot load {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    issues: list[str] = module.lock_issues(factory_root)
    return issues


def discover(factory_root: Path) -> list[Skill]:
    """Every role and external skill, validated; external skills must verify."""
    root = factory_root / "skills"
    issues = _external_lock_issues(factory_root)
    if issues:
        raise InstallError("external skills do not verify: " + "; ".join(issues))
    skills = [
        Skill(path.name, path, external=False)
        for path in sorted(root.iterdir())
        if path.is_dir() and path.name != "external"
    ]
    external = root / "external"
    if external.is_dir():
        skills += [
            Skill(path.name, path, external=True)
            for path in sorted(external.iterdir())
            if path.is_dir()
        ]
    names = [skill.name for skill in skills]
    if len(set(names)) != len(names):
        raise InstallError("two skills share a name")
    for skill in skills:
        validate_skill(skill.source)
    return skills


def tree_digest(directory: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.name != MARKER:
            digest.update(path.relative_to(directory).as_posix().encode("utf-8"))
            digest.update(b"\0" + str(path.stat().st_mode & 0o111).encode("ascii"))
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def _check_copy(destination: Path) -> None:
    if destination.is_symlink() or (
        destination.exists() and not (destination / MARKER).is_file()
    ):
        raise InstallError(f"{destination} exists and is not managed by ASF; refusing")


def _check_link(link: Path, managed_root: Path) -> None:
    for parent in reversed(link.parents):
        if parent.exists() and not parent.is_dir():
            raise InstallError(f"{parent} is not a directory; refusing")
    if link.is_symlink():
        # Compare the link's own target (its directory canonicalized, its last
        # name kept), so an alias of another skill is never taken over.
        current = Path(link.readlink())
        current = current if current.is_absolute() else link.parent / current
        expected = managed_root / link.name
        if (current.parent.resolve(), current.name) != (
            expected.parent.resolve(),
            expected.name,
        ):
            raise InstallError(f"{link} does not link to {expected}; refusing")
    elif link.exists():
        raise InstallError(f"{link} exists and is not managed by ASF; refusing")


def _install_copy(skill: Skill, destination: Path) -> None:
    _check_copy(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{skill.name}-", dir=destination.parent))
    try:
        copy = staging / skill.name
        shutil.copytree(skill.source, copy)
        (copy / MARKER).write_text(
            json.dumps(
                {"source": str(skill.source), "sha256": tree_digest(copy)},
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
        previous = staging / "previous"
        try:
            if destination.exists():
                destination.rename(previous)
            copy.rename(destination)
        except BaseException:  # including an interrupt: put the old copy back
            if previous.exists() and not destination.exists():
                previous.rename(destination)
            raise
    finally:
        # A failed recovery keeps the staging directory and its backup.
        if not ((staging / "previous").exists() and not destination.exists()):
            shutil.rmtree(staging, ignore_errors=True)


def _install_link(link: Path, target: Path, managed_root: Path) -> None:
    _check_link(link, managed_root)
    if link.is_symlink():
        link.unlink()
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(target, target_is_directory=True)


def _exclude_from_git(project: Path, patterns: list[str]) -> None:
    """Keep the machine-specific links out of the project's commits and tier."""
    git_path = subprocess.run(
        ("git", "rev-parse", "--git-path", "info/exclude"),
        cwd=project,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if git_path.returncode != 0:
        return  # not a Git repository: nothing to keep out of commits
    exclude = project / git_path.stdout.strip()
    present = (
        exclude.read_text(encoding="utf-8").splitlines() if exclude.is_file() else []
    )
    missing = [item for item in patterns if item not in present]
    if missing:
        exclude.parent.mkdir(parents=True, exist_ok=True)
        with exclude.open("a", encoding="utf-8") as handle:
            handle.write("".join(f"{item}\n" for item in missing))


def install(factory_root: Path, home: Path, projects: Sequence[Path] = ()) -> list[str]:
    """Install every skill globally and link it into ``projects``.

    Every destination is checked before anything changes, so a refusal leaves
    the installation untouched.
    """
    skills = discover(factory_root)
    global_root = home / ".agents" / "skills"
    links = [home / ".claude" / "skills"] + [
        project / tool / "skills"
        for project in projects
        for tool in (".agents", ".claude")
    ]
    for skill in skills:
        _check_copy(global_root / skill.name)
        for directory in links:
            _check_link(directory / skill.name, global_root)
    actions: list[str] = []
    for project in projects:
        _exclude_from_git(
            project,
            [
                f"/{tool}/skills/{skill.name}"
                for tool in (".agents", ".claude")
                for skill in skills
            ],
        )
    for skill in skills:
        copy = global_root / skill.name
        _install_copy(skill, copy)
        for directory in links:
            _install_link(directory / skill.name, copy, global_root)
        actions.append(f"installed {skill.name} -> {copy} (linked {len(links)} times)")
    return actions


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="asf-skills", description=__doc__)
    parser.add_argument(
        "--factory-root",
        default=str(Path(__file__).resolve().parents[2]),
        help="the ASF factory checkout (default: this checkout)",
    )
    # Accept --factory-root after the subcommand too (`asf-skills install --factory-root P`).
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--factory-root", default=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "check", parents=[shared], help="validate every skill without installing"
    )
    install_parser = commands.add_parser(
        "install", parents=[shared], help="install globally and link"
    )
    install_parser.add_argument("--home", default=str(Path.home()))
    install_parser.add_argument(
        "--project", action="append", default=[], help="repository to link into"
    )
    args = parser.parse_args(argv)
    factory_root = Path(args.factory_root).resolve()
    if not (factory_root / "skills").is_dir():
        print(
            f"error: no skills/ in {factory_root}; pass --factory-root with a "
            "checkout of https://github.com/sia104/asf",
            file=sys.stderr,
        )
        return 2
    try:
        if args.command == "check":
            for skill in discover(factory_root):
                print(
                    f"ok {skill.name}{' (external, pinned)' if skill.external else ''}"
                )
        else:
            for action in install(
                factory_root,
                Path(args.home).resolve(),
                [Path(item).resolve() for item in args.project],
            ):
                print(action)
    except (InstallError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
