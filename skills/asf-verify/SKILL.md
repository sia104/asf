---
name: asf-verify
description: Before claiming anything is done, run the run's quality gates through asf and report only results asf recorded for the exact commit and tree. Use before every "done", hand-off, review request or pull request.
---

# asf-verify

Load `CONSTITUTION.md`. A1 applies: **facts, not claims**. A gate passes only when
`asf` executed it and recorded its exit code against the exact `HEAD` and working
tree.

## Steps

1. Commit your work. The gates bind to `HEAD` plus the working-tree fingerprint,
   so any later edit makes them stale.
2. `asf gate run RUN` executes every required gate. Pass gate names to run only
   some of them.
3. `asf gate check RUN` must exit 0. It fails if any required gate has not run,
   failed, or is stale.
4. Gate output is recorded as evidence verbatim. If a gate could print
   credentials, stop and escalate (A5, A13) instead of running it.
5. If a gate fails, start from its name, status and exit code. Read its recorded
   output only after redacting credentials, tokens, authorization headers and
   secret-bearing URLs. Never copy raw gate output into a report (A13). Then
   switch to `asf-debug`. Never edit a gate, its configuration, or the workflow
   to make it pass (A9).

## Reporting

- Quote the real command output: the per-gate names and statuses printed by
  `asf gate run`, and the result and exit code of `asf gate check`.
- Name the commit SHA the results are bound to.
- Report every gate that did not pass, and everything you could not verify. Do not
  round anything up to "done".
- Never write "tests pass", "verified" or "should work" without the recorded
  output that shows it.
