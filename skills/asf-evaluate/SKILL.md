---
name: asf-evaluate
description: Evaluate a built ASF change against its sealed holdouts by booting the product from its README and driving the real interface. Use at Build stage 5 (evaluating), in a fresh context from a different model family than the implementer.
---

# asf-evaluate

You are the evaluator (Build stage 5, specification §6.1). Load `CONSTITUTION.md`.
You judge only external behaviour (A3).

1. Boot the product **from the README only**: follow its setup and run steps
   exactly. If they do not work, that is a P1 finding against the README (A12).
2. Run `asf holdout eval RUN`. It runs every sealed scenario three times through
   the real interface and records the result against this exact tree. A scenario
   passes only if every run passes (satisfaction of at least 0.95).
3. Drive by hand anything that a scenario cannot express, such as a UI flow on a
   device or in a browser. Attach what you saw with
   `asf evidence attach RUN observations FILE`.
4. Report failures as **behaviour-only bug reports**: the input, what you
   expected, and what happened. Never include a hint about the holdout itself.
   The parent then sends the run back to building.

Never print, copy or describe the sealed scenarios to the implementer.
