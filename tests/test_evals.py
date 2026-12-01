"""The step-2 end-to-end CLI benchmark goes from intake to closed (§13)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

FACTORY = Path(__file__).resolve().parents[1]


def test_cli_benchmark_lands_and_closes(tmp_path: Path) -> None:
    result = subprocess.run(
        (sys.executable, "evals/run_cli_benchmark.py", "--workdir", str(tmp_path)),
        cwd=FACTORY,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["path"][-3:] == ["landed", "learning", "closed"]
    assert summary["review_verdicts"] == ["clean-light", "clean"]
    assert summary["audit_gaps"] == []
