"""The factory eval suite: benchmarks land, ablations block (§12, step 7)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parents[1]


def suite(tmp_path: Path, *args: str) -> dict[str, dict[str, object]]:
    result = subprocess.run(
        (sys.executable, "evals/run_benchmarks.py", "--workdir", str(tmp_path), *args),
        cwd=FACTORY,
        capture_output=True,
        text=True,
        timeout=900,
    )
    assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-2000:]
    return {
        f"{item['benchmark']}/{item.get('ablate') or 'full'}": item
        for item in json.loads(result.stdout)["results"]
    }


def test_benchmarks_land_and_ablations_block(tmp_path: Path) -> None:
    results = suite(
        tmp_path,
        "--benchmark",
        "cli-wordcount",
        "--benchmark",
        "rest-todo",
        "--ablate",
        "review",
        "--ablate",
        "human",
    )
    full = results["cli-wordcount/full"]
    assert full["path"][-3:] == ["landed", "learning", "closed"]
    assert full["review_verdicts"] == ["clean-light", "clean"]
    assert full["audit_gaps"] == []
    assert results["rest-todo/full"]["holdouts"] == 3
    assert results["cli-wordcount/review"]["blocked_at"] == "evaluating"
    assert results["rest-todo/human"]["blocked_at"] == "go"


def test_baseline_covers_every_benchmark_and_part() -> None:
    sys.path.insert(0, str(FACTORY / "evals"))
    import run_benchmarks

    baseline = json.loads((FACTORY / "evals" / "baseline.json").read_text())
    names = sorted(p.name for p in run_benchmarks.BENCHMARKS.iterdir() if p.is_dir())
    expected = {
        f"{n}/{part}" for n in names for part in ("full", *run_benchmarks.PARTS)
    }
    assert set(baseline) == expected and all(baseline.values())
