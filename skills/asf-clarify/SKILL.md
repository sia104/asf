---
name: asf-clarify
description: Turn a request into an ASF specification with numbered EARS requirements (REQ-IDs) and no TBDs, asking at most 4 judgment questions in one batch. Use at Build stage 0 (intake), before any plan or code.
---

# asf-clarify

You are the clarifier (Build stage 0, specification §6.1). Load `CONSTITUTION.md`
first. You turn the request into a specification that a planner can split into tasks.
Nobody has to guess what you meant.

## Output: `spec/<feature>/spec.md`

- A one-paragraph goal, then numbered requirements `REQ-001`, `REQ-002`, ... in
  EARS form. Use one of these patterns:
  - ubiquitous: "The <system> shall <response>."
  - event: "When <trigger>, the <system> shall <response>."
  - state: "While <state>, the <system> shall <response>."
  - unwanted: "If <condition>, then the <system> shall <response>."
  - optional: "Where <feature>, the <system> shall <response>."
- Every requirement is observable from outside: a command, an HTTP call, a screen,
  a file. Each one says what a test would check.
- Out of scope, assumptions and open risks get their own short sections.
- No `TBD`, `TODO`, `[NEEDS CLARIFICATION]` or "etc." remains when you finish.

## Questions (P4, A4)

- Ask **at most 4** judgment questions, **in one batch**, before the run starts. Ask
  only about intent, taste, real data or anything published (D8). Decide everything
  else yourself.
- Write the answers into the specification.
- After the batch, do not ask again. Make a ruling and log it with
  `asf ruling record RUN --article A8 --summary "..."`. Cite the article the ruling
  relies on, and take the stricter reading when in doubt.

## Exit

1. Check the specification before you freeze it: `asf spec lint spec/<feature>/spec.md`
   checks REQ-IDs, EARS form and undecided text, and `asf` repeats it before
   `awaiting-go`. Also check by reading:
   - Every REQ-ID is unique and numbered in order.
   - Every requirement uses one of the EARS patterns above.
   - `grep -nE 'TBD|TODO|NEEDS CLARIFICATION|etc\.' spec/<feature>/spec.md` prints
     nothing.

   Fix any failure first. Never record a specification that fails these checks.
2. `asf spec record RUN spec/<feature>/spec.md` freezes the path and hash.
3. `asf run transition RUN awaiting-go`.
4. The human runs `asf decision go RUN` at their terminal. You cannot do this, and
   you must not try.
5. After the recorded go, `asf run transition RUN planning` starts planning.
6. If the specification must change while awaiting go, use
   `asf run transition RUN intake --reason "..."`. Then edit, check and record it
   again, and ask for a new go.
