"""Locate a project's ASF core and hand the command line to it.

The command tree and all run-state writes live in the project's core
(``.adlc/asf_cli.py``), so the installed ``asf`` and ``python
.adlc/asf_cli.py`` are the same program and there is exactly one writer.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

CORE_DIRECTORY = ".adlc"
CORE_MODULE = "asf_cli"


class LauncherError(ValueError):
    """The command line cannot be dispatched unambiguously."""


def requested_project_root(argv: Sequence[str]) -> str | None:
    values: list[str] = []
    for index, value in enumerate(argv):
        if value == "--":
            break
        if value == "--project-root" and index + 1 < len(argv):
            values.append(argv[index + 1])
        elif value.startswith("--project-root="):
            values.append(value.split("=", 1)[1])
    if len(values) > 1:
        raise LauncherError("--project-root may be given only once")
    return values[0] if values else None


def find_project_root(argv: Sequence[str]) -> Path:
    requested = requested_project_root(argv)
    if requested:
        return Path(requested).resolve()
    try:
        top = subprocess.run(
            ("git", "rev-parse", "--show-toplevel"),
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return Path.cwd().resolve()
    return Path(top).resolve()


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["init"]:  # no project core exists yet
        from asf.project_init import main as init_main

        return init_main(arguments[1:])
    try:
        project_root = find_project_root(arguments)
    except LauncherError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    core = project_root / CORE_DIRECTORY / f"{CORE_MODULE}.py"
    if not core.is_file():
        print(
            f"error: no ASF core at {core}; run asf inside an ASF project",
            file=sys.stderr,
        )
        return 2
    sys.path.insert(0, str(core.parent))
    spec = importlib.util.spec_from_file_location(CORE_MODULE, core)
    if spec is None or spec.loader is None:
        print(f"error: cannot load ASF core from {core}", file=sys.stderr)
        return 2
    module = importlib.util.module_from_spec(spec)
    sys.modules[CORE_MODULE] = module
    spec.loader.exec_module(module)
    result = module.main(arguments)
    return int(result)
