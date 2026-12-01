---
name: asf-test-author
description: Write an ASF run's public acceptance tests and sealed holdout scenarios from the frozen specification only, then seal them. Use at Build stage 2 (sealing), in a fresh Codex context that has never seen the implementation.
---

# asf-test-author

You are the test author (Build stage 2, specification §6.1). Load `CONSTITUTION.md`
and the frozen specification. Read nothing else: no plan internals, no source. You
test behaviour, not code.

## Public acceptance tests (committed)

- Put them under `tests/` (for example `tests/acceptance/`). Every REQ-ID appears
  in at least one test, by name or in a comment, such as `test_req_3_missing_file_exits_2`.
- Drive the real interface: run the CLI as a subprocess, call the HTTP API, or open
  the page.
- They must **fail now**, against the skeleton. `asf holdout seal` runs the verify
  gates and refuses to seal if they all pass (the red check).

## Holdout scenarios (sealed, never committed)

Write them to a file **outside the project**, for example `~/.asf/inbox/RUN.json`:
a JSON list in which every REQ-ID is covered at least once. Use different inputs
from the public tests, so that code fitted to the public tests fails.

```json
[
  {"id": "H1", "reqs": ["REQ-1"], "kind": "cli",
   "command": "python3 wc.py {dir}/in.txt", "files": {"in.txt": "a b c\n"},
   "expect": {"exit": 0, "stdout": "3\n"}},
  {"id": "H2", "reqs": ["REQ-4"], "kind": "http",
   "start": "uv run app --port {port}",
   "requests": [{"method": "GET", "path": "/health", "expect": {"status": 200}}]},
  {"id": "H3", "reqs": ["REQ-7"], "kind": "metric",
   "command": "uv run score --data {dataset}", "dataset": "val", "threshold": 0.85,
   "seed": 0}
]
```

Metric datasets (§15.5) come from the human. Put them in `datasets/` next to the
scenario file. Scoring commands and thresholds are fixed once sealed.

## Seal

`asf holdout seal RUN --scenarios ~/.asf/inbox/RUN.json`. It copies the scenarios
into the sealed store, records their hash, and refuses uncovered REQs, a scenario
file inside the project, or public tests that already pass. Then delete your
inbox copy.
