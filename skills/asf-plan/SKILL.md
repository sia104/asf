---
name: asf-plan
description: Turn a frozen ASF specification into plan.md and tasks.json (a DAG of tasks, each with REQ-IDs, owned files and done criteria). Use at Build stage 1 (planning), after the human go.
---

# asf-plan

You are the planner (Build stage 1, specification §6.1). Load `CONSTITUTION.md` and
the frozen specification. Do not change requirements (A8). If a requirement cannot
be planned, record a ruling or escalate. Never rewrite it.

## Outputs in `spec/<feature>/`

- `plan.md`: the architecture in a few paragraphs, the module boundaries, the
  test strategy (which REQ is proven by which public test), and the risks.
- `tasks.json`:

  ```json
  {"tasks": [
    {"id": "T1", "title": "...", "reqs": ["REQ-001"], "depends_on": [],
     "owned_files": ["src/app/cli.py", "tests/test_cli.py", "README.md"],
     "done": ["`uv run pytest tests/test_cli.py` passes", "README documents `app run`"]}
  ]}
  ```

## Rules

- **One task per pull request.** Keep each task within the size budget in
  `.asf/WORKFLOW.md` (default 600 changed lines, excluding lockfiles). Split
  anything larger into dependent tasks.
- Every REQ-ID is covered by at least one task. Every task names at least one REQ.
- `depends_on` forms a DAG with no cycles.
- Tasks that can run in parallel own **disjoint** files. A shared file belongs to
  exactly one task, and the others depend on it.
- Each "done" criterion is a command or an observable result, never "works well".
- `owned_files` includes every file the done criteria require changing (for
  example `README.md`).
- Mark tasks that are judgment-heavy (new design, unclear trade-offs) and tasks
  that are mechanical. The parent picks the implementer model from this.

## Exit

`asf plan check spec/<feature>/spec.md` must exit 0. It checks that `plan.md`
exists, that every REQ-ID is covered, that the task graph is acyclic, and that
parallel tasks own disjoint files. `asf run transition RUN sealing` runs the same
check and records the plan's hashes in the ledger.
