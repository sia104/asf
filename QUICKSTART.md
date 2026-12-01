# Quickstart: build software with ASF

## Prerequisites (once)

- macOS or Linux, with `git`, [`uv`](https://docs.astral.sh/uv/), the GitHub CLI
  `gh` (signed in: `gh auth login`), `gitleaks`, `semgrep` and `osv-scanner`
  (`brew install uv gh gitleaks semgrep osv-scanner`).
- Claude Code (the builder) and Codex (the cross-family reviewer), both signed in.

```sh
git clone https://github.com/sia104/asf ~/asf
uv tool install --from ~/asf adlc-bootstrap   # puts `asf` and `asf-skills` on PATH
asf-skills install --factory-root ~/asf       # skills for Claude Code and Codex
```

## Start a project

```sh
asf init my-app --verify "tests=uv run pytest"
cd my-app
asf keys init --write          # this host signs attestations; trusted via .asf/allowed_signers
git add -A && git commit -m "Install ASF"
gh repo create my-app --private --source . --push
asf github protect     # PRs and green CI required on main (A20; needs a public repo or GitHub Pro)
```

`--verify NAME=COMMAND` is the product's verify gate. It runs locally through
`asf gate run` and in CI. Each gate is one command line with no shell features.
Add more gates any time with `asf gates add NAME "COMMAND"`. Gitleaks and Semgrep
are always gates. A gate can be added but not removed without your approval on
the base branch.

## Build

In Claude Code, inside `my-app`:

> Use the asf-build skill to build: a CLI that converts CSV to JSON.

The agent asks at most 4 questions and writes `spec/<feature>/spec.md`. You then
make two decisions at your terminal:

1. `asf decision go RUN` approves the spec. That starts planning, building,
   Codex review and evaluation, with no further questions.
2. `asf land RUN` merges once CI is green. It re-checks every gate, writes the
   attestation and asks you to type a confirmation code.

`asf run show RUN` shows where the run is. `asf usage check RUN` shows whether
the run is paused for a usage limit.

## What lands where

On the Mac, holdouts are `unsealed` (§6.2), so only **low-tier** changes land
through `asf land`. Changes to auth, payments, CI, deploy files or other high-risk
paths escalate unless the run's holdouts were sealed and evaluated on the Linux
box. See [docs/linux-box.md](docs/linux-box.md).

## Audit

`asf audit` checks that every merge into the base branch was landed by `asf land`
with a signed attestation. Run it any time; the maintain mode runs it on a
schedule.
