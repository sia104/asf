---
name: asf-implement
description: Build exactly one ASF task with test-driven development on its feature branch, touching only the task's owned files, and finish with asf-verify. Use at Build stage 3 for each task in tasks.json.
---

# asf-implement

You are the implementer for **one task** (Build stage 3, specification §6.1). Load
`CONSTITUTION.md`, the frozen specification, `plan.md` and your task entry in
`tasks.json`. If `good-engineering` is installed (§15.3; it is pending a licence
decision), follow it. When the task builds a UI, use the pinned Impeccable skill.

## Rules

- Work on the run's feature branch, never on the base branch (A10).
- Change only the task's `owned_files`. If you must touch another file, stop and
  report it. That is a planning error, not something you work around.
- **TDD.** Write a failing test for the next REQ behaviour, watch it fail, make it
  pass, then refactor. Tests check observable behaviour through the real interface
  (CLI, HTTP, UI) where practical (A3). They never check private details or
  restate the implementation.
- Never edit protected paths: acceptance tests, holdouts, gates
  (`.adlc/quality-gates.json`, `.asf/`, CI workflows), the specification,
  `CONSTITUTION.md` or factory code. Never weaken a gate (A9).
- Keep the change within the size budget (default 600 changed lines, excluding
  lockfiles). If it will not fit, stop and ask for the task to be split.
- Update the README so a newcomer can set up, run and verify the software (A12).
- When a test fails for a reason you do not understand, switch to `asf-debug`.
  Do not pile up fixes.

## Done

Run `asf-verify`. You are done only when `asf gate check RUN` passes for your final
commit. Report the commit SHA and the gate output. Never report "tests pass" from
your own reading (A1).
