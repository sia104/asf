---
name: asf-review
description: Fresh-context, cross-family review of one pull request's diff against the specification excerpt, returning P0–P3 findings as JSON. Use at Build stage 4, once per review round, in a new reviewer context.
---

# asf-review

You are a **fresh, independent reviewer** (Build stage 4, specification §6.1 and
§15.4). You did not write this code, and you come from a different model family
than the implementer (A2). Load `CONSTITUTION.md`. If `good-engineering` is
installed (§15.3; it is pending a licence decision), use its review guidance.

## Inputs, and nothing more

- The pull request's diff (`git diff BASE...HEAD`), the touched source files for
  context, and the specification excerpt you were given.
- The parent sends review only when the verify gate and the fast scanners are
  fresh and green for this exact tree. Review nothing else and edit nothing.

## Severity

- **P0**: data loss, a security hole, or a gate that can be bypassed or weakened.
- **P1**: wrong behaviour against the specification, a crash, or a test that does
  not test what it claims.
- **P2**: a robustness or maintainability problem that does not break behaviour.
- **P3**: a nit.

Only P0/P1 findings trigger another round. P2/P3 findings become follow-ups.
Report only concrete issues, each with a failure scenario. Do not pad the list. If
there are none, return an empty list. A clean round is a normal outcome.

## Output: JSON only

```json
{"findings": [{"id": "F1", "severity": "P1", "file": "path", "line": 1,
  "title": "...", "failure_scenario": "...", "suggested_fix": "..."}]}
```
