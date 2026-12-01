"""``asf init``: set up a new or existing project to be built with ASF.

It installs the ASF core from the factory repository (bootstrap), records the
base branch, and replaces the factory's own gates with the project's: the
verify commands given with ``--verify NAME=COMMAND`` (run locally and in CI)
plus gitleaks and Semgrep (local, before every review).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from adlc_bootstrap.cli import BootstrapError, bootstrap_from_git, install_from_checkout

FACTORY = "https://github.com/sia104/asf.git"


def _git(target: Path, *arguments: str) -> str:
    return subprocess.run(
        ("git", *arguments), cwd=target, capture_output=True, text=True, check=True
    ).stdout.strip()


def init(
    target: Path, source: str, ref: str, verify: Sequence[str], visibility: str
) -> str:
    target.mkdir(parents=True, exist_ok=True)
    if not (target / ".git").exists():
        _git(target, "init", "-q", "-b", "main")
    branch = _git(target, "symbolic-ref", "--short", "HEAD")
    local = Path(source)
    if local.is_dir():
        install_from_checkout(
            local,
            target,
            source_repository=str(local.resolve()),
            source_ref=ref,
            source_commit=_git(local, "rev-parse", "HEAD"),
        )
    else:
        bootstrap_from_git(target, source_repository=source, source_ref=ref)
    (target / ".adlc" / "config.json").write_text(
        json.dumps(
            {"base_branch": branch, "repository_visibility": visibility}, indent=2
        )
        + "\n",
        encoding="utf-8",
    )
    command = [sys.executable, str(target / ".adlc" / "asf_cli.py")]
    command += ["--project-root", str(target), "gates", "init"]
    for item in verify:
        command += ["--verify", item]
    subprocess.run(command, check=True, capture_output=True, text=True)
    return branch


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(prog="asf init", description=__doc__)
    parser.add_argument("target", nargs="?", default=".")
    parser.add_argument(
        "--verify",
        action="append",
        default=[],
        help="NAME=COMMAND for the product's verify gate, e.g. "
        "'tests=uv run pytest' (repeatable; add more later with `asf gates add`)",
    )
    parser.add_argument("--source", default=FACTORY, help="factory repo or checkout")
    parser.add_argument("--ref", default="master")
    parser.add_argument(
        "--visibility", choices=("private", "public"), default="private"
    )
    args = parser.parse_args(list(argv))
    target = Path(args.target).resolve()
    try:
        branch = init(target, args.source, args.ref, args.verify, args.visibility)
    except (BootstrapError, subprocess.CalledProcessError, OSError) as error:
        detail = getattr(error, "stderr", "") or ""
        print(f"error: {error} {detail}".strip(), file=sys.stderr)
        return 2
    print(f"ASF installed in {target} (base branch {branch}).")
    print("Next: commit, push to an origin on GitHub, then ask your agent to use")
    print("the asf-build skill. Install the skills once with `asf-skills install`.")
    return 0
