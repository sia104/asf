"""Factory eval suite: end-to-end benchmarks and ablations (§12 AC1-AC3, step 7).

Each benchmark in ``evals/benchmarks/<name>/`` (spec, plan, tasks, holdouts and a
reference solution) is built through every §8 state, from ``intake`` to
``closed``, by the real ``asf`` core in a throwaway project with a local
``origin``: spec lint, plan check, sealed holdouts with the red check, gates,
the review loop, holdout evaluation, the README test, a signed ``asf land`` and
``asf audit``. It checks the factory's plumbing, not an agent: the reference
solution stands in for the implementer, canned verdicts for the reviewers and a
fake ``gh`` for GitHub (CI comes from running the project's tests on the pushed
head; merging makes a real merge commit). The human's challenges are answered on
a pseudo-terminal.

An **ablation** removes one harness part and expects the factory to block the
run. The ablation passes only if the run is blocked. Parts: ``gates``,
``review``, ``holdouts``, ``readme``, ``signing`` and ``human``.

Usage: python evals/run_benchmarks.py [--benchmark NAME ...] [--ablate PART ...]
       [--all] [--workdir DIR]
Prints JSON results; exit 0 when every benchmark lands and every ablation blocks.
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
BENCHMARKS = FACTORY / "evals" / "benchmarks"
sys.path.insert(0, str(FACTORY / ".asf"))
from project_gates import core_copy_ignore  # noqa: E402

PARTS = ("gates", "review", "holdouts", "readme", "signing", "human")
FEATURE = "feature/benchmark"
WORKFLOW = """name: ASF
on: [push]
jobs:
  verify:
    runs-on: ubuntu-24.04
    steps:
      - name: Verify
        run: {gate}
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


def hermetic_environment(work: Path, project: Path, gate: str) -> dict[str, str]:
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
    gh.write_text(FAKE_GH.format(python=sys.executable, gate=gate), encoding="utf-8")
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
            f"{' '.join(args)} exited {result.returncode}:\n{result.stdout[-1500:]}"
            f"\n{result.stderr}"
        )
    return result.stdout


def asf(env: dict[str, str], project: Path, *args: str) -> str:
    return run(env, project, sys.executable, ".asf/asf_cli.py", *args)


def asf_as_human(
    env: dict[str, str], project: Path, *args: str, answer: bytes | None = None
) -> str:
    """Run asf on a pseudo-terminal and type its challenge back, as the human."""
    pid, descriptor = pty.fork()
    if pid == 0:  # child
        os.chdir(project)
        os.execve(sys.executable, [sys.executable, ".asf/asf_cli.py", *args], env)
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
            os.write(descriptor, (answer or match.group(1)) + b"\n")
            answered = True
    os.close(descriptor)
    status = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    if status != 0:
        raise BenchmarkError(
            f"asf {' '.join(args)} exited {status}:\n{output.decode()}"
        )
    return output.decode(errors="replace")


def new_project(work: Path, env: dict[str, str], gate: str, sign: bool) -> Path:
    project = work / "project"
    project.mkdir()
    shutil.copytree(
        FACTORY / ".asf",
        project / ".asf",
        ignore=core_copy_ignore(FACTORY / ".asf"),
    )
    for name in (".codex", ".github"):
        shutil.copytree(FACTORY / name, project / name)
    for name in ("AGENTS.md", "CONSTITUTION.md", ".gitignore"):
        shutil.copy2(FACTORY / name, project / name)
    (project / ".asf" / "quality-gates.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "workflow": ".github/workflows/asf.yml",
                "required_commands": [gate],
                "required_gates": [
                    {"name": "verify", "command": gate, "execution_mode": "argv"}
                ],
                "required_fragments": {},
            }
        ),
        encoding="utf-8",
    )
    (project / ".github" / "workflows" / "asf.yml").write_text(
        WORKFLOW.format(gate=gate), "utf-8"
    )
    (project / "tests").mkdir()
    (project / "tests" / "__init__.py").write_text("", encoding="utf-8")
    if sign:
        asf(env, project, "keys", "init", "--write")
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


def record_review(
    env: dict[str, str],
    project: Path,
    run_id: str,
    work: Path,
    effort: str,
    findings: list[dict[str, str]],
    kind: str = "general",
) -> str:
    path = work / f"findings-{effort}-{kind}.json"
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
            "--kind",
            kind,
        )
    )
    return str(entry["verdict"])


def build(name: str, work: Path, ablate: str | None) -> dict[str, object]:
    """Run one benchmark; with ``ablate``, skip that part of the harness."""
    source = BENCHMARKS / name
    config = json.loads((source / "benchmark.json").read_text(encoding="utf-8"))
    gate = config["verify"]
    env = hermetic_environment(work, work / "project", gate)
    env["ASF_STORE"] = str(work / "store")
    project = new_project(work, env, gate, sign=ablate != "signing")
    step = "intake"

    def stage(label: str) -> None:
        nonlocal step
        step = label

    try:
        request = work / "request.txt"
        request.write_text(f"Build the {name} benchmark.\n", encoding="utf-8")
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
        spec = project / "spec" / name
        spec.mkdir(parents=True)
        shutil.copy2(source / "spec.md", spec / "spec.md")
        relative = f"spec/{name}/spec.md"
        asf(env, project, "spec", "lint", relative)
        asf(env, project, "spec", "record", run_id, relative)
        asf(env, project, "run", "transition", run_id, "awaiting-go")
        stage("go")
        asf_as_human(
            env,
            project,
            "decision",
            "go",
            run_id,
            answer=b"000000" if ablate == "human" else None,
        )
        stage("planning")
        asf(env, project, "run", "transition", run_id, "planning")
        for item in ("plan.md", "tasks.json"):
            shutil.copy2(source / item, spec / item)
        asf(env, project, "plan", "check", relative)
        asf(env, project, "run", "transition", run_id, "sealing")

        # Stage 2: the test author's public tests (red now) and sealed holdouts.
        stage("sealing")
        shutil.copytree(
            source / "solution" / "tests", project / "tests", dirs_exist_ok=True
        )
        holdouts = work / "inbox" / "holdouts.json"
        holdouts.parent.mkdir()
        shutil.copy2(source / "holdouts.json", holdouts)
        asf(env, project, "holdout", "seal", run_id, "--scenarios", str(holdouts))
        run(env, project, "git", "switch", "-q", "-c", FEATURE)
        asf(env, project, "run", "transition", run_id, "building")

        # Stage 3: the reference solution stands in for the implementer.
        stage("building")
        shutil.copytree(source / "solution", project, dirs_exist_ok=True)
        asf(
            env,
            project,
            "ruling",
            "record",
            run_id,
            "--article",
            "A8",
            "--summary",
            "took the stricter reading of an ambiguous requirement",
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
        run(env, project, "git", "commit", "-qm", f"{name} (T1)")
        if ablate != "gates":
            asf(env, project, "gate", "run", run_id)
        asf(env, project, "size")
        stage("reviewing")
        asf(env, project, "run", "transition", run_id, "reviewing")

        # Stage 4: a light round, then the strong round declares clean.
        verdicts = []
        if ablate != "review":
            verdicts.append(
                record_review(
                    env,
                    project,
                    run_id,
                    work,
                    "medium",
                    [{"severity": "P2", "title": "name the usage error"}],
                )
            )
            verdicts.append(record_review(env, project, run_id, work, "xhigh", []))
        stage("evaluating")
        asf(env, project, "run", "transition", run_id, "evaluating")

        # Stage 5: the sealed holdouts through the real interface (A3).
        if ablate != "holdouts":
            outcome = json.loads(asf(env, project, "holdout", "eval", run_id))
            if not outcome["passed"]:
                raise BenchmarkError(f"holdouts failed: {outcome['scenarios']}")
        stage("hardening")
        asf(env, project, "run", "transition", run_id, "hardening")

        # Stage 6: the README test by another family (A12).
        if ablate != "readme":
            log = work / "readme.log"
            log.write_text("followed README: setup, run and verify worked\n")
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
                str(log),
            )
        stage("landing")
        asf(env, project, "run", "transition", run_id, "landing")

        # Stage 7: land through the pull request, then audit the base.
        run(env, project, "git", "push", "-q", "-u", "origin", FEATURE)
        asf_as_human(env, project, "land", run_id)
        head = run(env, project, "git", "rev-parse", "HEAD").strip()
        run(env, project, "git", "fetch", "-q", "origin")
        if run(env, project, "git", "rev-parse", "origin/master^2").strip() != head:
            raise BenchmarkError("origin/master is not a merge of the landed head")
        audit = json.loads(asf(env, project, "audit"))
        stage("learning")
        asf(env, project, "run", "transition", run_id, "learning")
        asf(env, project, "retro", "record", run_id, "--none", "clean benchmark run")
        asf(env, project, "run", "transition", run_id, "closed")
        asf(env, project, "run", "validate", run_id)
    except BenchmarkError as error:
        if ablate is None:
            return {
                "benchmark": name,
                "passed": False,
                "step": step,
                "error": str(error)[-2000:],
            }
        return {
            "benchmark": name,
            "ablate": ablate,
            "passed": True,
            "blocked_at": step,
            "error": str(error).strip().splitlines()[-1][-300:],
        }
    if ablate is not None:
        return {
            "benchmark": name,
            "ablate": ablate,
            "passed": False,
            "error": "the run landed without this part; it is not load-bearing",
        }
    manifest = json.loads(
        (project / ".asf" / "evidence" / "runs" / run_id / "manifest.json").read_text()
    )
    return {
        "benchmark": name,
        "passed": manifest["lifecycle"]["current_state"] == "closed"
        and not audit["gaps"],
        "path": [
            *manifest["lifecycle"]["history"],
            manifest["lifecycle"]["current_state"],
        ],
        "review_verdicts": verdicts,
        "holdouts": manifest["holdouts"]["count"],
        "attestation_sha256": manifest["attestation"]["sha256"],
        "audit_gaps": audit["gaps"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--benchmark", action="append", default=[])
    parser.add_argument("--ablate", action="append", default=[], choices=PARTS)
    parser.add_argument("--all", action="store_true", help="every benchmark and part")
    parser.add_argument("--workdir", help="keep the projects here")
    args = parser.parse_args(argv)
    names = args.benchmark or sorted(p.name for p in BENCHMARKS.iterdir() if p.is_dir())
    parts = list(PARTS) if args.all else args.ablate
    base = Path(args.workdir or tempfile.mkdtemp(prefix="asf-eval-")).resolve()
    results = []
    for name in names:
        for ablate in [None, *parts]:
            work = base / name / (ablate or "full")
            work.mkdir(parents=True, exist_ok=True)
            results.append(build(name, work, ablate))
    print(json.dumps({"results": results}, indent=2))
    return 0 if all(item["passed"] for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
