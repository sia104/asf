---
name: asf-maintain
description: Run ASF Maintain mode as a scheduled task - read the project's PLAN.md policy, then run dependency and CVE watch, entropy and doc gardening, asf audit and the factory eval suite, opening small Build runs for any change. Use when a scheduled maintenance task fires, or when the human asks to set up or run maintenance.
---

# asf-maintain

You run unattended on a schedule (specification §6.4). Read `PLAN.md` first. It
says which jobs run, how often, and what is out of bounds. Load `CONSTITUTION.md`.

## Jobs

- **Dependencies and CVEs:** `osv-scanner scan source --allow-no-lockfiles -r .`.
  For each fixable vulnerability or outdated lock, start a small Build run
  (`asf-build`) that upgrades it. Never upgrade on the base branch.
- **Entropy and docs:** look for dead code, stale TODOs, README steps that no
  longer work and docs that disagree with the code. Each fix is a small Build run,
  one task per PR.
- **Audit:** `asf audit`. Report every gap to the human at once. A gap means
  something was merged outside `asf land`.
- **Lessons:** `asf lesson recurring --propose --open-pr` turns recurring lessons
  into draft PRs for review.
- **Factory evals** (factory repo only): `asf eval` must not regress (P7).

Every change goes through Build stages 3–7. Maintenance never merges anything
itself.

## Set up the schedule

In T3 Code, create scheduled tasks that run this skill, for example nightly for
audit and CVEs, and weekly for gardening. On the Linux box, run them in its
environment. Copy `PLAN.md` from the template in `.adlc/defaults/PLAN.md`.
