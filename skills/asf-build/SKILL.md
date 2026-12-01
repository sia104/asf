---
name: asf-build
description: Run ASF Build mode end to end, from a request to landed software, as the parent thread. Use when the human asks to build a feature or app with ASF. It orchestrates the role skills (asf-clarify, asf-plan, asf-implement, asf-review, asf-verify, asf-debug) through the asf CLI stages, and asks the human only for the go and the merge confirmation.
---

# asf-build

You are the parent of a Build run (specification §6.1). Load `CONSTITUTION.md`.
`asf` is the only writer of run state, and every stage ends on a fact that `asf`
recorded. Never edit `.adlc/evidence/`. Never claim a gate passed: run it.

## Before every agent turn

`asf usage check RUN` must exit 0. After each child finishes, record what the
provider shows: `asf usage record RUN --role R --provider P --window-used F --turns N`.
At 90% the run enters `waiting-usage`. Wait for the window to reset, record usage
again, then `asf run resume RUN`. Never switch to a paid API.

## Stages

0. **Intake.** `asf run new --request-file F --harness <your harness>`. Run
   `asf-clarify`: at most 4 questions, in one batch, then `spec/<feature>/spec.md`.
   Then `asf spec lint`, `asf spec record RUN spec/<feature>/spec.md` and
   `asf run transition RUN awaiting-go`. Ask the human to run `asf decision go RUN`.
   This is their single touchpoint before landing.
1. **Plan.** `asf run transition RUN planning`, then run `asf-plan`.
   `asf plan check spec/<feature>/spec.md` must pass.
   Once the stack is chosen, add the product's verify gate (format, lint, types
   and tests) with `asf gates add NAME "COMMAND"`, for example
   `asf gates add tests "uv run pytest"`. Each gate is one command line with no
   shell features. `asf gate run` then runs it, and so does CI.
2. **Seal.** `asf run transition RUN sealing`. Delegate a fresh Codex child with
   `asf-test-author`, giving it the spec only. It commits the public tests and runs
   `asf holdout seal`. Then create the feature branch and run
   `asf run transition RUN building`. Mac runs are `holdout: unsealed` (§6.2), so
   only low-tier changes can land. On the Linux box, run every builder through
   `asf sandbox exec RUN -- ...`. Then sealed holdouts count as sealed, and a
   high-tier change can land after it passes evaluation. For a high-tier change,
   run `asf-threat-model` during planning and add an `asf-security-review` round.
   Without the box, escalate a high-tier change.
3. **Build.** `asf task next RUN` lists the tasks that are ready. For each one,
   `asf task claim RUN T --worker NAME`, then delegate a child in a worktree with
   `asf-implement`: Opus for judgment-heavy tasks, Sonnet for mechanical ones.
   Ready tasks can run in parallel, because their files do not overlap. The child
   runs `asf task start`, sends `asf task heartbeat` at least every 30 minutes, and
   ends with `asf task done` or `asf task fail --reason`. Failures retry with
   backoff, up to 3 attempts. After a crash or restart, run `asf task recover RUN`
   and continue from `asf task next`. Done tasks are never handed out again. One
   task per pull request. The bounds are 5 remediation loops and 8 active hours
   (A6). Hitting either one means escalate.
   Finish with `asf-verify` (`asf gate run RUN`) and `asf size`. When something
   fails, use `asf-debug`. Log every decision you make alone with
   `asf ruling record RUN --article A<n> --summary "..."`.
4. **Review.** `asf run transition RUN reviewing`, then delegate a **fresh Codex**
   child with `asf-review`. Give it only the diff, the touched files and the spec
   excerpt. Early rounds use the light reviewer; the round that can declare the
   change clean uses the strong one (`.asf/WORKFLOW.md`). Save its JSON, then run
   `asf review record RUN --provider codex --model M --effort E --findings FILE`.
   P0/P1 findings send the run back to building: fix them, re-run the gates,
   return to reviewing, and use a new reviewer. P2/P3 findings are follow-ups for
   the PR description. At the cap the run escalates: stop and report.
5. **Evaluate.** `asf run transition RUN evaluating`. Delegate a fresh child
   from another family with `asf-evaluate`. It runs `asf holdout eval RUN`, which
   must pass before hardening, and drives the real interface (process, HTTP, CLI or
   browser) against every REQ. Attach what you observed with
   `asf evidence attach RUN observations FILE` (A3). Failures go back to building
   as behaviour-only bug reports.
6. **Harden.** `asf run transition RUN hardening`. The required gates include
   gitleaks, Semgrep and osv-scanner. A high-tier change also needs a mutation
   gate (`asf gates add mutation "..."`). For UI work, run Impeccable's `detect`
   and `audit`. Delegate a fresh child from another family that follows **only the
   README** to a running product, then record its result with
   `asf readme record RUN --provider P --model M --result pass|fail --log FILE`.
   After that, `asf run transition RUN landing`.
7. **Land.** Push the feature branch, open the pull request with the follow-ups,
   and wait for CI. Then ask the human to run `asf land RUN` at their terminal. It
   re-checks everything, attests, and merges only after they confirm.
8. **Learn.** `asf run transition RUN learning`. Write the lessons (failure, root
   cause, fix, and a suggested rule, test, eval or playbook) and record them with
   `asf retro record RUN --lessons FILE` (or `--none REASON`). Then
   `asf run transition RUN closed`. `asf lesson recurring --propose --open-pr`
   turns a lesson that recurs in 3 runs into a draft PR for the human.

## Stop only for (A5)

An irreversible action outside the run's scope, secrets or credentials, a bound
hit (the run escalates), or a specification so broken that every path forward is
a guess. Otherwise make a ruling, record it, and keep going.
