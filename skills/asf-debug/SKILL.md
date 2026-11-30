---
name: asf-debug
description: Isolate the root cause of a failure before changing any code, then make one minimal fix with a regression test. Use when a test, gate, build or behaviour fails for a reason that is not yet proven.
---

# asf-debug

Load `CONSTITUTION.md`. A11 applies: **isolate the root cause before making several
corrective changes**, unless safety or urgency requires otherwise.

## Method

1. **Reproduce.** Find the smallest command that shows the failure. Record its
   output and exit status, but **redact** credentials, tokens, authorization
   headers and secret-bearing URLs first. If a command can print secrets, record
   only the symptom and exit status (A13). Unless you are sure it is
   deterministic, run it twice.
2. **Localise.** Narrow it down by bisection: inputs, commits (`git bisect`), layers
   or configuration. Change one variable at a time, and write down each hypothesis
   and the observation that rejected it.
3. **Prove the cause.** You have the root cause when you can say *why* it fails and
   predict a variation that will or will not fail, then confirm that prediction.
   "It went away" is not proof.
4. **Fix once.** Write a regression test that fails for this cause, make the
   smallest change that fixes it, and watch the test pass. Revert any exploratory
   edits.
5. **Check the environment** before blaming the code: tool versions, lockfiles, a
   stale build, a stale gate. Check variables and Git settings one at a time, and
   only for presence or known non-secret values (for example
   `test -n "$VAR" && echo set`, `git config --get core.autocrlf`). Never dump
   `env`, `printenv`, `git config --list` or remote URLs, because they can carry
   credentials (A13).

## Never

- Never weaken, skip or delete a test or gate to get green (A9).
- Never retry a flaky step until it passes. Report the flakiness as a finding.
- Never change several things at once and keep whatever happened to work.

## Report

Give the symptom, the reproduction command, the root cause (with the evidence
that proves it), the fix and the regression test. If the cause is a reusable
failure, give it to `retrospect-it` as a lesson (A19).
