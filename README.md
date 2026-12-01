# ASF: Autonomous Software Factory

A spec or a goal goes in; tested, working, documented software comes out and
lands on the base branch with verifiable evidence. You decide what to build,
answer one batch of at most four questions, approve the spec and approve the
merge. Claude and Codex agents do the rest, and a deterministic `asf` command
line checks every step, so an agent's word never moves a run forward.

**New here? Start with [QUICKSTART.md](QUICKSTART.md).** The approved
specification is [`specs/asf-v1.md`](specs/asf-v1.md), and the rules every agent
loads are in [`CONSTITUTION.md`](CONSTITUTION.md).

## How it works

| Ask your agent to... | Skill | Your part |
| --- | --- | --- |
| build a feature or an app | `asf-build` | `asf decision go`, then `asf land` |
| release a version | `asf-release` | answer at most 4 questions |
| research a goal with 4–12 agents for 12–48 hours | `asf-lab` | write `GOALS.md` |
| keep a project healthy on a schedule | `asf-maintain` | write `PLAN.md` and schedule it |

A Build run moves through fixed stages. `asf` owns the state and refuses any edge
whose facts are missing:

```
intake → awaiting-go → planning → sealing → building → reviewing → evaluating → hardening → landing → landed → learning → closed
```

| Stage | Who | What `asf` checks before it moves on |
| --- | --- | --- |
| intake | `asf-clarify` | `asf spec lint`: numbered REQ-IDs in EARS form, nothing TBD; the spec hash is frozen; **your go** |
| planning | `asf-plan` | `asf plan check`: every REQ covered, an acyclic task DAG, disjoint files for parallel tasks |
| sealing | `asf-test-author` | public tests name every REQ and fail now (red check); holdout scenarios go to a sealed store |
| building | `asf-implement` | tasks from `asf task next`; `asf gate run` passes for this exact commit and tree; size within budget |
| reviewing | `asf-review`, `asf-security-review` | a fresh reviewer from another model family; P0/P1 sends the run back; only the strong reviewer can declare it clean |
| evaluating | `asf-evaluate` | `asf holdout eval`: every sealed scenario passes 3 times through the real interface |
| hardening | | gitleaks, Semgrep and osv-scanner gates; mutation gate at the high tier; a README test by another family |
| landing | **you** | `asf land`: green CI on the PR head, a signed attestation, your confirmation, then the merge |
| learning | `retrospect-it` | `asf retro record`: lessons go to `lessons.jsonl`; lessons that recur become draft PRs |

Bounds (3 review rounds at the low tier and 6 at the high tier, 5 remediation
loops, 8 active hours) escalate to you. A usage limit pauses the run in
`waiting-usage` until the window resets. There is no fallback to paid APIs.

## Trust model

- **Facts, not claims.** A gate passes only when `asf` ran it. The result is
  bound to the commit and the working-tree fingerprint, and recorded in a
  hash-chained ledger under `.asf/evidence/`.
- **Builder is not judge.** Reviewers, evaluators and README testers must come
  from a different model family than the implementer.
- **Holdouts.** Scenarios written from the spec alone sit outside the project in
  `~/.asf/store/`. On the Linux box, builders run under bubblewrap
  (`asf sandbox exec`), which makes the core, gates, specs, acceptance tests and
  constitution read-only, and hides the sealed store and your credentials. Mac
  runs are `holdout: unsealed` and can land only low-risk changes.
- **Risk tiers.** `asf tier` computes the tier from changed paths, labels and the
  target branch. Auth, payments, crypto, migrations, CI, deploy, releases and the
  factory itself are high risk. A change cannot lower its own tier.
- **No weakening.** Removing or loosening a gate, a constitution article or a
  pinned skill is a hard error until a human approves it on the base branch.
- **Signed landings.** `asf land` signs each attestation with the host's SSH key
  into `refs/notes/asf-attestations`. `asf audit` flags any merge that `asf land`
  did not make.
- **Factory evals.** `asf eval` builds a CLI and a REST API end to end, then
  removes one safeguard at a time and requires the run to be blocked. It runs
  nightly, and a regression blocks factory changes.

## Commands

Run `asf --help` for the full list. Every command works inside an ASF project.

| Area | Commands |
| --- | --- |
| Setup | `asf init DIR --verify NAME=CMD`, `asf gates add NAME CMD`, `asf keys init --write`, `asf github protect`, `asf-skills install` |
| Runs | `asf run new\|show\|validate\|transition\|resume`, `asf ruling record`, `asf usage record\|check`, `asf tier`, `asf size` |
| Build stages | `asf spec lint\|record`, `asf decision go`, `asf plan check`, `asf holdout seal\|eval`, `asf task ...`, `asf gate run\|check`, `asf review record`, `asf readme record`, `asf land`, `asf retro record` |
| Linux box | `asf sandbox exec RUN -- CMD` |
| Lab | `asf board post\|list\|serve`, `asf queue request\|work`, `asf lab report` |
| Release and maintain | `asf release status`, `asf audit`, `asf lesson recurring --propose --open-pr` |
| Factory | `asf eval [--update-baseline]`, `asf skills verify\|vendor` |

## Configuration

| File | Purpose |
| --- | --- |
| `.asf/quality-gates.json` | the project's required gates (`asf gates`); CI must run the same verify commands |
| `.asf/config.json` | base branch and repository visibility |
| `.asf/WORKFLOW.md` | high-risk paths, size budget, review caps, reviewer models, usage pause threshold (defaults in `.asf/defaults/WORKFLOW.md`) |
| `.asf/allowed_signers` | hosts trusted to sign landings |
| `CONSTITUTION.md` | articles every agent follows; a project may add articles, never weaken them |
| `PLAN.md`, `GOALS.md` | maintenance policy, and lab targets with a fixed benchmark command |

## Repository layout

```
.asf/            everything ASF in a project: the core (Python, standard library
                  only) and its tests, gates, WORKFLOW.md and the git-ignored evidence
src/asf/          the installed `asf` launcher, `asf init` and `asf-skills`
skills/           ASF skills; skills/external/ holds pinned third-party skills
.codex/skills/    retrospect-it, which the learning stage uses
evals/            benchmarks, ablations and the eval baseline
specs/asf-v1.md   the approved specification
docs/linux-box.md setting up the unattended Linux box
```

## Developing ASF

```sh
uv sync --frozen --extra dev && uv sync --project .asf --frozen --extra dev
uv run --project .asf --frozen pytest .asf/tests      # core
uv run --frozen pytest                                   # launcher, installer, evals
uv run --frozen ruff check . && uv run --frozen ruff format --check .
uv run --project .asf --frozen mypy --config-file .asf/pyproject.toml .asf/asf_cli.py
gitleaks dir . && semgrep scan --config p/default --error .
uv run --frozen asf eval                                 # full eval suite, about 4 minutes
```

`master` is protected. Every change goes through a pull request, and CI must pass
before it can merge: `asf-core` (core), `quality` (lint, types, tests and
benchmarks) and `sandbox` (the tamper suite under real bubblewrap). The factory's
own changes are high tier.

## Limits

- Human confirmations (`asf decision go`, `asf land`) are typed at a terminal. An
  agent with its own pseudo-terminal could answer them. The sandbox narrows this,
  and `asf audit` detects any merge without a valid signature.
- On the Mac, the core runs from the project's checkout. Changes to `.asf/` are
  always high risk, and only sandboxed runs on the Linux box make the core
  read-only to builders.
- Agents keep network access inside the sandbox; restrict egress with the host
  firewall (see [docs/linux-box.md](docs/linux-box.md)).
- The eval suite checks the factory's plumbing with reference solutions. Real
  agent runs against `evals/specs/` measure the agents themselves.
