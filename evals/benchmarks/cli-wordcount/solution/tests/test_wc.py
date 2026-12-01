"""Public acceptance tests: run the real CLI (one test per REQ)."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "wc.py"


def run(*args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        (sys.executable, str(CLI), *args),
        input=stdin,
        capture_output=True,
        text=True,
        timeout=30,
    )


class WordCount(unittest.TestCase):
    def test_req_1_counts_a_file(self) -> None:
        """REQ-1."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "words.txt"
            path.write_text("one two\nthree  four\n", encoding="utf-8")
            self.assertEqual(run(str(path)).stdout, "4\n")

    def test_req_2_counts_standard_input(self) -> None:
        """REQ-2."""
        self.assertEqual(run(stdin="a b c").stdout, "3\n")

    def test_req_3_missing_file_exits_2(self) -> None:
        """REQ-3."""
        result = run("/nonexistent/words.txt")
        self.assertEqual(result.returncode, 2)
        self.assertIn("no such file", result.stderr)


if __name__ == "__main__":
    unittest.main()
