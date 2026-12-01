"""End-to-end CLI benchmark for the Build-mode walking skeleton (§13 step 2).

Drives one run of the word-count benchmark through every §8 state, from
``intake`` to ``closed``, using the real ``asf`` core in a throwaway project
with a local ``origin``. It checks the factory's plumbing, not an agent: the
reference solution stands in for the implementer's output, a canned verdict for
the Codex reviewer, and a fake ``gh`` for GitHub. The fake ``gh`` reports CI
from actually running the project's tests on the pushed head, and merges by
fast-forwarding ``origin/master``. The human's two touchpoints (the go and the
merge confirmation) are answered on a pseudo-terminal, as a human would.

Usage: python evals/run_cli_benchmark.py [--workdir DIR]
Exit 0 and a JSON summary when the run closes with the change landed.
"""

from __future__ import annotations

import argparse
import json
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

FACTORY = Path(__file__).resolve().parents[1]
BENCHMARK = FACTORY / "evals" / "cli-wordcount"
GATE = "python3 -m unittest discover -s tests"
FEATURE = "feature/wordcount"
WORKFLOW = f"""name: ADLC
on: [push]
jobs:
  verify:
    runs-on: ubuntu-24.04
    steps:
      - name: Unit tests
        run: {GATE}
"""
FAKE_GH = """#!{python}
import json, os, subprocess, sys
project = os.environ["ASF_EVAL_PROJECT"]
def git(*a):
    return subprocess.run(("git", *a), cwd=project, capture_output=True,
                          text=True, check=True).stdout.strip()
args = sys.argv[1:]
if args[:2] == ["pr", "view"]:
    head = git("ls-remote", "origin", "refs/heads/" + args[2]).split()[0]
    ci = subprocess.run({gate!r}.split(), cwd=project, capture_output=True)
    print(json.dumps({{"number": 1, "url": "https://github.example/eval/pull/1",
        "state": "OPEN", "headRefOid": head, "baseRefName": "master",
        "statusCheckRollup": [{{"name": "verify",
            "conclusion": "SUCCESS" if ci.returncode == 0 else "FAILURE"}}]}}))
elif args[:2] == ["pr", "merge"]:
    sha = args[args.index("--match-head-commit") + 1]
    git("fetch", "-q", "origin", "master")
    tree = git("rev-parse", sha + "^{{tree}}")
    merge = git("commit-tree", tree, "-p", "FETCH_HEAD", "-p", sha, "-m", "Merge PR 1")
    git("push", "origin", merge + ":refs/heads/master")
else:
    sys.exit(1)
"""


class BenchmarkError(RuntimeError):
    pass


def hermetic_environment(work: Path, project: Path) -> dict[str, str]:
    home = work / "home"
    (home / "no-hooks").mkdir(parents=True)
    config = home / "gitconfig"
    config.write_text(
        "[init]\n\tdefaultBranch = master\n[user]\n\tname = ASF Eval\n"
        "\temail = eval@example.invalid\n[commit]\n\tgpgSign = false\n"
        f"[core]\n\thooksPath = {home / 'no-hooks'}\n",
        encoding="utf-8",
    )
    gh = work / "bin" / "gh"
    gh.parent.mkdir()
    gh.write_text(FAKE_GH.format(python=sys.executable, gate=GATE), encoding="utf-8")
    gh.chmod(0o755)
    env = {
        key: value for key, value in os.environ.items() if not key.startswith("GIT_")
    }
    env.update(
        HOME=str(home),
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=str(config),
        GIT_TERMINAL_PROMPT="0",
        PATH=f"{gh.parent}{os.pathsep}{env.get('PATH', '')}",
        ASF_EVAL_PROJECT=str(project),
    )
    return env


def run(env: dict[str, str], cwd: Path, *args: str) -> str:
    result = subprocess.run(
        args,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )
    if result.returncode != 0:
        raise BenchmarkError(
            f"{' '.join(args)} exited {result.returncode}:\n{result.stderr}"
        )
    return result.stdout


def asf(env: dict[str, str], project: Path, *args: str) -> str:
    return run(env, project, sys.executable, ".adlc/asf_cli.py", *args)


def asf_as_human(env: dict[str, str], project: Path, *args: str) -> str:
    """Run asf on a pseudo-terminal and type its challenge back, as the human."""
    pid, descriptor = pty.fork()
    if pid == 0:  # child
        os.chdir(project)
        os.execve(sys.executable, [sys.executable, ".adlc/asf_cli.py", *args], env)
    output, answered, deadline = b"", False, time.monotonic() + 300
    while time.monotonic() < deadline:
        if not select.select([descriptor], [], [], 1)[0]:
            continue
        try:
            chunk = os.read(descriptor, 4096)
        except OSError:
            break
        if not chunk:
            break
        output += chunk
        match = re.search(rb"Type ([0-9a-f]{6}) to confirm", output)
        if match and not answered:
            os.write(descriptor, match.group(1) + b"\n")
            answered = True
    os.close(descriptor)
    status = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    if status != 0:
        raise BenchmarkError(
            f"asf {' '.join(args)} exited {status}:\n{output.decode()}"
        )
    return output.decode(errors="replace")


def new_project(work: Path, env: dict[str, str]) -> Path:
    project = work / "wordcount"
    project.mkdir()
    shutil.copytree(
        FACTORY / ".adlc",
        project / ".adlc",
        ignore=shutil.ignore_patterns("evidence", "__pycache__", ".venv", ".*_cache"),
    )
    for name in (".codex", ".github"):
        shutil.copytree(FACTORY / name, project / name)
    for name in ("AGENTS.md", "CONSTITUTION.md", ".gitignore"):
        shutil.copy2(FACTORY / name, project / name)
    gate = {"name": "unit-tests", "command": GATE, "execution_mode": "argv"}
    (project / ".adlc" / "quality-gates.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "workflow": ".github/workflows/adlc.yml",
                "required_commands": [GATE],
                "required_gates": [gate],
                "required_fragments": {},
            }
        ),
        encoding="utf-8",
    )
    (project / ".github" / "workflows" / "adlc.yml").write_text(WORKFLOW, "utf-8")
    (project / "tests").mkdir()
    (project / "tests" / "__init__.py").write_text("", encoding="utf-8")
    run(env, project, sys.executable, ".adlc/asf_cli.py", "keys", "init", "--write")
    origin = work / "origin.git"
    run(env, work, "git", "init", "-q", "--bare", "-b", "master", str(origin))
    for command in (
        ("git", "init", "-q", "-b", "master"),
        ("git", "add", "."),
        ("git", "commit", "-qm", "ASF core"),
        ("git", "remote", "add", "origin", str(origin)),
        ("git", "push", "-q", "-u", "origin", "master"),
    ):
        run(env, project, *command)
    return project


def benchmark(work: Path) -> dict[str, object]:
    project_dir = work / "wordcount"
    env = hermetic_environment(work, project_dir)
    project = new_project(work, env)
    request = work / "request.txt"
    request.write_text("Build a word-count CLI.\n", encoding="utf-8")
    run_id = asf(
        env,
        project,
        "run",
        "new",
        "--request-file",
        str(request),
        "--harness",
        "claude-code",
    ).strip()

    # Stage 0: intake. The clarifier's spec, linted and frozen; the human go.
    spec_dir = project / "spec" / "wordcount"
    spec_dir.mkdir(parents=True)
    shutil.copy2(BENCHMARK / "spec.md", spec_dir / "spec.md")
    asf(env, project, "spec", "lint", "spec/wordcount/spec.md")
    asf(env, project, "spec", "record", run_id, "spec/wordcount/spec.md")
    asf(env, project, "run", "transition", run_id, "awaiting-go")
    asf_as_human(env, project, "decision", "go", run_id)

    # Stage 1: plan. Stage 2: seal (unsealed on the Mac, §6.2).
    asf(env, project, "run", "transition", run_id, "planning")
    for name in ("plan.md", "tasks.json"):
        shutil.copy2(BENCHMARK / name, spec_dir / name)
    asf(env, project, "plan", "check", "spec/wordcount/spec.md")
    asf(env, project, "run", "transition", run_id, "sealing")
    run(env, project, "git", "switch", "-q", "-c", FEATURE)
    asf(env, project, "run", "transition", run_id, "building")

    # Stage 3: build. The reference solution stands in for the implementer.
    shutil.copytree(BENCHMARK / "solution", project, dirs_exist_ok=True)
    asf(
        env,
        project,
        "ruling",
        "record",
        run_id,
        "--article",
        "A8",
        "--summary",
        "words are whitespace-separated tokens (stricter reading)",
    )
    asf(
        env,
        project,
        "usage",
        "record",
        run_id,
        "--role",
        "implementer",
        "--provider",
        "claude",
        "--window-used",
        "0.2",
        "--turns",
        "12",
    )
    run(env, project, "git", "add", ".")
    run(env, project, "git", "commit", "-qm", "Word count CLI (T1)")
    asf(env, project, "gate", "run", run_id)
    asf(env, project, "size")
    asf(env, project, "run", "transition", run_id, "reviewing")

    # Stage 4: review loop. A light round, then the strong round declares clean.
    verdicts = []
    for effort, findings in (
        ("medium", [{"severity": "P2", "title": "name the usage error"}]),
        ("xhigh", []),
    ):
        path = work / f"findings-{effort}.json"
        path.write_text(json.dumps(findings), encoding="utf-8")
        entry = json.loads(
            asf(
                env,
                project,
                "review",
                "record",
                run_id,
                "--provider",
                "codex",
                "--model",
                "gpt-6.2-sol",
                "--effort",
                effort,
                "--findings",
                str(path),
            )
        )
        verdicts.append(entry["verdict"])
    asf(env, project, "run", "transition", run_id, "evaluating")

    # Stage 5: evaluate through the real CLI (A3; procedural until step 3).
    observed = work / "acceptance.log"
    sample = work / "sample.txt"
    sample.write_text("the quick brown fox\n", encoding="utf-8")
    output = run(env, project, sys.executable, "wc.py", str(sample))
    if output != "4\n":
        raise BenchmarkError(f"the CLI printed {output!r} for four words")
    observed.write_text(f"wc.py sample.txt -> {output}", encoding="utf-8")
    asf(env, project, "evidence", "attach", run_id, "observations", str(observed))

    # Stages 6-7: harden (the required gates) and land through the PR.
    asf(env, project, "run", "transition", run_id, "hardening")
    readme = work / "readme.log"
    readme.write_text("README: setup none, run `python3 wc.py`, verify passed\n")
    asf(
        env,
        project,
        "readme",
        "record",
        run_id,
        "--provider",
        "codex",
        "--model",
        "gpt-6.2-sol",
        "--result",
        "pass",
        "--log",
        str(readme),
    )
    asf(env, project, "run", "transition", run_id, "landing")
    run(env, project, "git", "push", "-q", "-u", "origin", FEATURE)
    asf_as_human(env, project, "land", run_id)
    head = run(env, project, "git", "rev-parse", "HEAD").strip()
    run(env, project, "git", "fetch", "-q", "origin")
    landed = run(env, project, "git", "rev-parse", "origin/master").strip()
    if run(env, project, "git", "rev-parse", "origin/master^2").strip() != head:
        raise BenchmarkError("origin/master is not a merge of the landed head")
    audit = json.loads(asf(env, project, "audit"))

    # Learning: the retrospective, then close.
    asf(env, project, "run", "transition", run_id, "learning")
    asf(env, project, "retro", "record", run_id, "--none", "clean benchmark run")
    asf(env, project, "run", "transition", run_id, "closed")
    asf(env, project, "run", "validate", run_id)
    manifest = json.loads(
        (project / ".adlc" / "evidence" / "runs" / run_id / "manifest.json").read_text()
    )
    return {
        "run_id": run_id,
        "state": manifest["lifecycle"]["current_state"],
        "path": [
            *manifest["lifecycle"]["history"],
            manifest["lifecycle"]["current_state"],
        ],
        "review_verdicts": verdicts,
        "attestation_sha256": manifest["attestation"]["sha256"],
        "landed_merge": landed,
        "audit_gaps": audit["gaps"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--workdir", help="keep the benchmark project here")
    args = parser.parse_args(argv)
    work = Path(args.workdir or tempfile.mkdtemp(prefix="asf-eval-")).resolve()
    work.mkdir(parents=True, exist_ok=True)
    try:
        summary = benchmark(work)
    except BenchmarkError as error:
        print(f"benchmark failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    return 0 if summary["state"] == "closed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
