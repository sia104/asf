# ADLC

**New here? Start with [QUICKSTART.md](QUICKSTART.md).**

Canonical reusable **AI-assisted Application Development Life Cycle (ADLC)**.

Current version: **V0.6**

Repository: `https://github.com/sia104/ADLC`

The ADLC is designed to provide a small, deterministic, evidence-driven development workflow that can be installed into new or existing software projects and progressively improved using observed failures and lessons from real development runs.

The design intentionally separates:

* deterministic workflow controls;
* reusable Codex skills;
* human approval gates;
* application/product code;
* evidence and retrospective analysis.

The ADLC should evolve incrementally rather than becoming a large agent-orchestration framework.

---

## ADLC evolution

The current development history is:

* **V0** — initial `spec-it` and `implement-it` workflow with deterministic CI.
* **V0.1** — improved specification discipline after observing silent requirement expansion.
* **V0.2** — added independent `test-it`, runtime verification, documentation requirements, and structured evidence capture.
* **V0.3** — added deterministic lifecycle orchestration, repository preflight, evidence improvements, Git workflow governance, and `retrospect-it`.
* **V0.4** — automated Git/GitHub bootstrap, feature-branch publication, pull-request creation, and public-repository safety checks.
* **V0.5** — added versioned ADLC bootstrap distribution so the reusable ADLC can be installed into projects without manually copying files.
* **V0.6** — hardened deterministic quality gates, run provenance, evidence locality, traceability, retrospective workflow, PR title intent, and base-branch preparation.
* **ASF V1 (approved, in delivery)** — evolves the ADLC into an Autonomous Software Factory. Delivery step 1 (§13.1, "harden the reused core") is implemented: see [ASF core](#asf-core-delivery-step-1).

---

## Next: Autonomous Software Factory (ASF V1)

> **Status:** approved (2026-11-27). The specification is [`specs/asf-v1.md`](specs/asf-v1.md). Delivery step 1 replaced the V0.6 run lifecycle and evidence CLI with the `asf` core described in [ASF core](#asf-core-delivery-step-1); sections further below that describe V0.6 run commands are historical.

The goal: a spec or goal goes in; tested, working, documented software comes out and lands on the base branch with verifiable evidence. The human decides what to build, answers one batch of up to four judgment questions, and steers on taste. Agents do the rest.

Planned design (see the spec for details):

* **Control plane:** T3 Code threads, worktree-isolated child agents, environment links and scheduled tasks, running on Claude and Codex subscriptions across a Mac (interactive) and a Linux box over Tailscale (unattended).
* **Deterministic core:** an `asf` CLI, evolved from `.adlc/`, is the only writer of run state. It executes gates itself, computes the risk tier, keeps a hash-chained ledger and performs the merge. Agent claims never advance state.
* **Builder ≠ judge:** Opus builds; a fresh Codex reviewer repeats rounds until one finds no accepted issues; hidden holdout scenarios, written from the spec before implementation, are run against the real app by a separate evaluator.
* **Risk-tiered autonomy:** the agent merges once its tier's gates pass. High-risk changes also require GitHub CI and a second independent reviewer.
* **Modes:** Build (spec → landed software), Lab (multi-agent research against a measurable goals file), Maintain (scheduled), Release (decide first, then run unattended).

Design basis: StrongDM Software Factory, Anthropic's long-running harness posts, OpenAI Symphony and harness engineering, GitHub Spec Kit, Superpowers, the `good-engineering` skill, Impeccable, and Tristan Manchester's "How I work with agents".

---

## ASF core (delivery step 1)

Step 1 hardens the reused core. The deterministic core still lives in `.adlc/`
and is driven by one command, `asf`, which is the only writer of run state.

### Setup, run and verify

```bash
uv sync --frozen --extra dev                 # installs the locked `asf` entry point
uv sync --project .adlc --frozen --extra dev # core verification environment
uv run --frozen asf --help                   # or: python .adlc/asf_cli.py --help
uv run --frozen asf tier                     # risk tier of the current change
```

Verify with the commands in [ADLC verification](#adlc-verification) and
[Canonical repository development](#canonical-repository-development).

### Commands

| Command | Status |
| --- | --- |
| `asf run new --request-file F` | creates a run in `intake` |
| `asf run show\|validate RUN` | state, and ledger plus evidence-hash validation |
| `asf run transition RUN STATE [--reason R]` | takes one §8 edge; every guard checks executed facts |
| `asf run resume RUN [--article A]` | returns from `waiting-usage` or `escalated` to the prior state (escalated needs a human ruling that cites a constitution article) |
| `asf size [--base REF]` | changed lines (excluding lockfiles) against the §15.4 budget; exits 1 when over |
| `asf skills verify [--upstream]` / `asf skills vendor NAME --repository URL --commit SHA --path P --license SPDX --license-file F` | checks / vendors pinned external skills (§15.3) |
| `asf ruling record RUN --article A --summary S` | logs a P4 ruling; refused without an existing article of [`CONSTITUTION.md`](CONSTITUTION.md) |
| `asf spec record RUN PATH` | freezes the spec path and hash during `intake` |
| `asf spec lint PATH` / `asf plan check SPEC` | REQ-IDs in EARS form with nothing TBD / `plan.md` and `tasks.json` beside the spec: every REQ covered, acyclic DAG, disjoint files for parallel tasks. `intake → awaiting-go` and `planning → sealing` run them. |
| `asf decision go RUN` | the human "go"; requires typing a random challenge on `/dev/tty` |
| `asf gate run RUN [NAME...]` / `asf gate check RUN` | executes required gates; checks they passed for this exact `HEAD` and tree |
| `asf tier [--label L] [--run-id RUN]` | computes the risk tier (§7) |
| `asf evidence ...`, `asf lesson ...` | evidence attachment and candidate lessons |
| `asf review record RUN --provider P --model M --effort E --findings F` | records a review round (§15.4): the gates must be fresh and green, and the reviewer must be from another model family. P0/P1 findings return the run to `building`. Only the strong reviewer can declare it clean, and hitting the round cap escalates. `reviewing → evaluating` needs a clean round for the current tree, and an unsealed run (§6.2) passes `evaluating → hardening → landing` only at the low tier. |
| `asf land RUN` | from `landing`: re-checks the tier gates, the clean review and an unchanged, committed tree. It requires the pull request (`gh`) to be open against the base at this head with green CI, writes the attestation into the ledger, asks the human to confirm at their terminal (A14), merges with `--match-head-commit` and moves the run to `landed`. `landing → landed` is reachable only this way. |
| `asf retro record RUN --lessons F \| --none REASON` | appends structured lessons (failure, root cause, fix, a suggested rule, test, eval or playbook) to `.adlc/evidence/lessons.jsonl` (§15.6), or records that there are none. `learning → closed` requires it. |
| `asf holdout seal RUN --scenarios F` / `asf holdout eval RUN` | seals holdout scenarios (CLI, HTTP or metric) outside the project after checking REQ coverage, public tests naming every REQ, and the red check / runs them 3× against this tree. `evaluating → hardening` needs a passing evaluation when holdouts were sealed. |
| `asf task list\|next\|claim\|start\|heartbeat\|done\|fail\|recover` | task sub-states of the plan DAG (§8): ready tasks have their dependencies done and no file overlap with a task in flight. Failures retry with backoff, up to 3 attempts, and stale tasks are re-queued on resume (AC4). |
| `asf sandbox exec RUN -- CMD` | runs a builder under bubblewrap on Linux: protected paths are read-only, and the sealed store and credentials are hidden (§6.2). |
| `asf keys init [--write]` | creates this host's SSH signing key (`~/.asf/keys/attest`) and prints its line for `.asf/allowed_signers` (with `--write`, appends it; land that file through a PR) |
| `asf audit [--base REF]` | every merge on the base since `.asf/allowed_signers` was added carries a signed attestation of its merged head (a git note in `refs/notes/asf-attestations`, written by `asf land`). It reports merges made outside `asf land`, direct pushes and forged notes (AC3 e, AC8), and exits 1 on any gap. |
| `asf readme record RUN --provider P --model M --result pass\|fail --log F` | the README test (A12): a fresh agent from another family followed only the README. `hardening → landing` needs a pass for this tree, and at the high tier a `mutation*` gate. |
| `asf github protect [--check JOB]` | branch protection on the base: PRs and the workflow jobs required, no force-push or deletion, admins included (A20) |
| `asf lesson recurring [--min 3] [--propose] [--open-pr]` | lessons whose suggestion recurs across runs; proposals become draft PRs (§15.6) |
| `asf release status [--base REF]` | last tag, merges since, audit result and open runs; exit 1 when an audit gap makes it unreleasable (§6.5) |
| `asf board post\|list\|serve`, `asf queue request\|work`, `asf lab report` (all `--lab NAME`) | Lab mode (§6.3). The board (`~/.asf-lab/`) is shared with agents and has one-level replies and @mentions. The FIFO queue runs the GOALS.md benchmark on a requested commit with a fixed seed. Results (`~/.asf/lab/`, hidden from the sandbox) come only from the worker. The report ranks branches by goals met. |
| `asf eval [--update-baseline]` | the factory eval suite (`evals/`): the CLI and REST benchmarks built from intake to closed, plus six ablations that must each be blocked. It compares the results with `evals/baseline.json`, exits 1 on any regression (P7), and runs nightly. |

### Guarantees

* **State machine (§8).** `intake → awaiting-go → planning → sealing → building → reviewing → evaluating → hardening → landing → landed → learning → closed`, with the failure edges `reviewing|evaluating|hardening|landing → building` and `awaiting-go → intake`, plus `any → waiting-usage|escalated|abandoned`. Suspensions resume to the exact prior state. An exit whose facts belong to a later step fails closed with `not implemented (step N)`. `sealing → building` tags the run `holdout: unsealed` (§6.2): Mac runs cannot seal holdouts.
* **Gates only from executed checks.** No command accepts an asserted pass: the V0.6 `gate`, `stage`, `verification`, `ci`, `merge-context`, `publish`, `close` and generic `decision` commands and the transition outcome argument are gone. A gate result must match its immutable execution record, the hash-chained ledger must be intact, and a result is stale once `HEAD` or the working-tree fingerprint changes. A gate that changes the tree it checks fails.
* **Constitution (§15.1).** [`CONSTITUTION.md`](CONSTITUTION.md) holds numbered, versioned articles that restate P1–P7 and the AGENTS.md rules. Bootstrap installs it. A project may add articles. Removing or changing an article is a weakened gate (`constitution-weakened`). The check compares the working tree, the index and `HEAD` against each base ref and against the inherited article digests the core ships in `.adlc/defaults/constitution-articles.json`, which also guards a project's first commit. The file must be strict plain Markdown: no raw HTML, code fences, link reference definitions, or control and line-separator characters. A ruling cites an article of the approved constitution, and the ledger records the SHA-256 of the cited text. `CONSTITUTION.md` is always high risk.
* **Pinned external skills (§15.3).** Third-party skills are vendored under `skills/external/<name>/` at an exact 40-character commit SHA, with their upstream licence files copied in as `UPSTREAM-*`. `skills/external.lock.json` records the repository, the commit, the SPDX licence, the SHA-256 of every vendored file and which files are executable. A floating reference, a missing licence, or a vendored file whose bytes or mode differ from the lock is a hard preflight error (`external-skill-unpinned`). `asf skills verify` runs the same check. `asf skills vendor` fetches exactly the pinned commit and copies the blobs and modes straight from its Git tree, so symlinks, submodules and checkout conversions cannot leak in. It stages the new tree and swaps it in under a project lock, restoring the previous tree and lock on failure. An update re-vendors at a new SHA, so its pull request shows the upstream diff. The preflight check is offline and trusts the lock's hashes; `asf skills verify --upstream` re-fetches each pinned commit and compares bytes and modes, so a lock edited together with a vendored file is caught. Run it for any change under `skills/external`. `.gitattributes` turns off line-ending conversion for `skills/external/**`, so a fresh checkout keeps the locked bytes. Pinned: Impeccable (`pbakaus/impeccable` at `89dd7ea`, Apache-2.0, with its NOTICE); the Semgrep gate excludes three of its vendored browser scripts (human-approved under A9), which stay hash-locked. `good-engineering` (`tristanmanchester/agent-skills` at `2b11ad4`) has no upstream licence and is vendored with the author's permission: `LicenseRef-author-permission` plus a locked `PERMISSION.md` (`asf skills vendor --permission-file`).
* **Quality-gate weakening is a hard error** in preflight, `asf run new`, `asf gate run` and gate checks, compared against both the local and the `origin` base branch.
* **Risk tier (§7)** is computed from changed paths (committed and uncommitted), labels (which can only raise it) and target (high-risk target branches, public-repository first publish). High-risk paths are configured in [`.asf/WORKFLOW.md`](.asf/WORKFLOW.md) (TOML front matter). The bundled default is in `.adlc/defaults/WORKFLOW.md`. Patterns are the union of a non-removable floor, the base-branch config and the working-tree config, so a change cannot lower its own tier.
* **Hermetic tests.** Every test runs with an isolated `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_NOSYSTEM=1`, no inherited `GIT_*` variables, no hooks, no signing and an unusual default branch, so host Git configuration cannot change results.

### Cost controls (§15.4)

The `[review]` and `[usage]` tables of the WORKFLOW.md front matter
([`.asf/WORKFLOW.md`](.asf/WORKFLOW.md), with the defaults bundled in
`.adlc/defaults/WORKFLOW.md`) set the size budget (600 changed lines excluding
lockfiles), the blocking severities (P0, P1), the round caps (3 low, 6 high), the
light and strong reviewer models, and the usage pause threshold (90%). A change
cannot loosen its own controls: the effective value is the strictest of the base
branch (or the defaults) and the working tree.

* **Size budget.** `asf size` measures from the merge base with the base branch,
  or with `--base REF` for a stacked PR. `building → reviewing` is refused when
  the change is over budget.
* **Usage ledger.** `asf usage record RUN --role R --provider P --window-used F
  [--turns N]` records subscription usage per role and run. At or over
  `usage.pause_at` the run enters `waiting-usage`, and `asf usage check RUN`
  exits 1, so no new agent turns start. `asf run resume` is refused until usage
  for that provider is recorded below the threshold, after the window resets. The
  numbers come from the provider's own usage display, so this check is procedural.
* **Deterministic checks first.** gitleaks (history and working tree) and
  Semgrep (`p/default`) are required quality gates, so the existing
  `building → reviewing` guard refuses review while the verify gates or the fast
  scanners are missing, stale or red. Install them locally (`brew install gitleaks
  semgrep`). The gate workflow's actions are pinned to commit SHAs, and the core's
  uv environment has a 7-day dependency cooldown (`exclude-newer`), to satisfy
  Semgrep's supply-chain rules.

### Role skills (§15.2)

The step-2 role skills are authored once in [`skills/`](skills/):
`asf-clarify`, `asf-plan`, `asf-implement`, `asf-debug`, `asf-verify` and
`asf-review`. Each one loads `CONSTITUTION.md` and uses only existing `asf`
commands. They are installed for Claude Code and Codex by `asf-skills` (§5).

### Installing skills (§5)

Skills are authored once in [`skills/`](skills/): the step-2 role skills
`asf-clarify`, `asf-plan`, `asf-implement`, `asf-debug`, `asf-verify` and
`asf-review`, plus the pinned external skills in `skills/external/`. Install them
for Claude Code and Codex:

```bash
uv run --frozen asf-skills check                       # validate front matter; external skills must verify
uv run --frozen asf-skills install                     # ~/.agents/skills/<name> (copy) + ~/.claude/skills/<name> (link)
uv run --frozen asf-skills install --project ../myapp  # also link <repo>/.agents/skills and <repo>/.claude/skills
```

The installer replaces only entries it manages: copies with its marker file, and
links into `~/.agents/skills`. It checks every destination before it changes
anything, so a refusal leaves the installation untouched.

### Known limitations of step 1

These are accepted by the specification for interactive runs on the Mac (§6.2 and §9: tampering "can't be prevented interactively" and is made detectable by `asf audit`):

* **Human decisions are procedural.** An agent that allocates its own pseudo-terminal could answer the `/dev/tty` challenge. Sandboxed runs (step 3) and `asf audit` (step 4) close this.
* **The core runs from the project's working tree.** `asf` executes `.adlc/asf_cli.py` from the checkout, so a change to the core can change its own checks. Such a change is always high risk (`.adlc/**` is in the non-removable floor). Making the core read-only to builders is step 3, and verifying attestations is step 4.
* **Labels come from the caller** and can only raise the tier. `asf land` (step 2) reads the authoritative pull-request labels.
* **Regression edges** (for example `landing → building`) need only a reason. They can never produce a pass.

---

# Architecture

The reusable ADLC consists of four main components:

```text
.adlc/
.codex/skills/
.github/workflows/adlc.yml
AGENTS.md
```

Their responsibilities are intentionally separate.

## `.adlc/`

Contains deterministic ADLC infrastructure, including:

* lifecycle state machine;
* evidence capture;
* repository preflight;
* Git/GitHub operations;
* configuration;
* quality-gate definitions;
* schemas;
* ADLC tests;
* ADLC version information.

The ADLC runtime should perform deterministic work wherever practical rather than delegating predictable operations to an LLM.

## `.codex/skills/`

Contains reusable AI skills:

```text
spec-it
implement-it
test-it
retrospect-it
```

### `spec-it`

Turns a user request into a minimally sufficient, testable product specification.

Mandatory requirements should originate from:

* the user's explicit request;
* a requirement necessary to remove material ambiguity;
* an explicit human-approved design choice.

Unrequested enhancements should normally remain optional rather than silently becoming requirements.

### `implement-it`

Implements an approved specification.

It must not silently redefine or weaken requirements.

It creates or updates appropriate deterministic tests and user-facing setup/run documentation.

### `test-it`

Independently verifies the implementation against the approved specification.

It operates separately from implementation and reports:

* verified acceptance criteria;
* failures;
* unverified criteria;
* verification gaps.

It does not silently repair production code.

### `retrospect-it`

Analyses a completed ADLC evidence run and proposes evidence-backed lessons.

Trust level:

```text
OBSERVE / PROPOSE ONLY
```

It may propose changes to future ADLC versions, but it must never directly modify or promote changes to:

* `AGENTS.md`;
* skills;
* CI;
* tests;
* ADLC tooling;
* application code.

Human approval is required before a proposed lesson becomes an ADLC change.

---

# Lifecycle

The normal development lifecycle is:

```text
user request
    ↓
preflight
    ↓
evidence run creation
    ↓
spec-it
    ↓
HUMAN SPECIFICATION APPROVAL
    ↓
feature branch
    ↓
implement-it
    ↓
test-it
    ↓
remediation loop if required
    ↓
push feature branch
    ↓
create pull request
    ↓
CI
    ↓
HUMAN REVIEW
    ↓
HUMAN MERGE
    ↓
close evidence run
    ↓
retrospect-it
    ↓
candidate lessons
    ↓
HUMAN RATCHeT DECISION
```

The lifecycle controller rejects invalid transitions where practical.

For example:

* implementation should not begin before specification approval;
* implementation should not occur directly on the base branch;
* CI should not be treated as complete before a pull request exists;
* merge should not be recorded before the required preceding gates;
* retrospective analysis should operate on completed runs.

Human review and merge remain human-controlled gates.

---

# Bootstrap a new project

The `adlc-bootstrap` command installs the versioned reusable ADLC.

This removes the need to manually copy `.adlc`, `.codex`, `.github`, and `AGENTS.md` into every new project.

## Requirements

Bootstrap requires:

* Git;
* Python 3.12 or newer;
* `uv`.

For full GitHub automation during an ADLC run, also install and authenticate:

* GitHub CLI (`gh`).

---

## Create a new project

Install ADLC V0.6 into a new directory:

```bash
uvx --from git+https://github.com/sia104/ADLC@v0.6.0 \
  adlc-bootstrap init my-project
```

Then:

```bash
cd my-project
```

The project should contain approximately:

```text
my-project/
├── .adlc/
│   ├── VERSION
│   ├── install.json
│   ├── config.json
│   ├── evidence.py
│   ├── lifecycle.py
│   ├── preflight.py
│   ├── gitops.py
│   ├── quality-gates.json
│   ├── schema/
│   ├── tests/
│   ├── pyproject.toml
│   └── uv.lock
├── .codex/
│   └── skills/
│       ├── spec-it/
│       ├── implement-it/
│       ├── test-it/
│       └── retrospect-it/
├── .github/
│   └── workflows/
│       └── adlc.yml
├── .gitignore
└── AGENTS.md
```

---

## Install into an existing project

From the existing project's root:

```bash
uvx --from git+https://github.com/sia104/ADLC@v0.6.0 \
  adlc-bootstrap init .
```

The bootstrapper does not silently overwrite conflicting existing files.

If an existing managed file differs from the ADLC version being installed, bootstrap stops and reports the conflict.

Identical files may be reused safely.

---

# Version provenance

Every installed ADLC records its installation provenance in:

```text
.adlc/install.json
```

This includes information such as:

* installed ADLC version;
* source repository;
* release/tag;
* source commit;
* installation timestamp;
* hashes of managed files.

This allows development evidence to be tied to the exact ADLC version that produced it.

The canonical ADLC version is stored in:

```text
.adlc/VERSION
```

For this release:

```text
V0.6
```

The corresponding Git release/tag is:

```text
v0.6.0
```

Projects should normally bootstrap from an immutable release tag rather than from `master`.

---

# Managed versus project-owned files

The bootstrapper installs only reusable ADLC components.

It does **not** copy canonical-repository-only files such as:

```text
specs/
README.md
root canonical pyproject.toml
root canonical uv.lock
.git/
```

Application requirements, source code, tests, and product documentation remain owned by the consuming project.

This separation is deliberate.

---

# Configuration

Reusable configuration lives in:

```text
.adlc/config.json
```

The current default configuration is:

```json
{
  "base_branch": "master",
  "repository_visibility": "private"
}
```

The configuration is intentionally small.

Do not expand it into a general configuration framework without demonstrated need.

---

# Git and GitHub automation

During an ADLC run, deterministic tooling can:

* detect whether Git is already configured;
* initialise a repository when necessary;
* verify Git identity;
* detect or create an `origin`;
* create a GitHub repository when needed;
* use the configured repository visibility;
* create and use a feature branch;
* push the feature branch;
* create a pull request;
* record Git and GitHub context in evidence.

The ADLC must not silently replace an existing Git repository or remote.

Human review and merge are not automated.

---

# Public repository safety

The default repository visibility is `private` (ASF V1 §9: new repositories
default to private). Set `repository_visibility` to `public` only for a project
that is meant to be published.

Before first publication to a public repository, the ADLC performs deterministic checks for obvious publication hazards such as:

* private keys;
* credentials;
* tokens;
* `.env` files;
* common secret-bearing configuration;
* content already rejected by evidence secret protections.

The scanner is intentionally narrow.

It does not attempt to determine whether source code is commercially, legally, or personally sensitive.

Users remain responsible for deciding whether a project is suitable for public publication.

---

# Evidence

Each ADLC development run creates structured evidence under:

```text
.adlc/evidence/
```

Run evidence is local and is ignored by Git by default.

Evidence may include:

* original user request;
* approved specification;
* skill and constitution versions;
* Git context;
* stage outcomes;
* deterministic verification;
* CI results;
* human decisions;
* failures;
* interventions;
* derived observations;
* candidate lessons.

Raw evidence and derived interpretation are kept separate.

Evidence is designed to support:

```text
development run
      ↓
evidence
      ↓
retrospective
      ↓
candidate lesson
      ↓
human review
      ↓
future ADLC improvement
```

The ADLC must never automatically promote an AI-generated lesson into workflow policy.

After successful run closure, retrospective is recorded as the required pending
next action. The workflow should invoke `retrospect-it`; completion records
whether any candidate lessons were proposed, and those lessons remain proposals
until a human promotes them.

---

# ADLC verification

The reusable ADLC has its own environment under:

```text
.adlc/
```

This keeps ADLC verification separate from the application's dependencies.

Synchronise the ADLC verification environment with:

```bash
uv sync --project .adlc --frozen --extra dev
```

Run ADLC tests:

```bash
uv run --project .adlc --frozen pytest .adlc/tests
```

Run ADLC linting and the format check:

```bash
uv run --project .adlc --frozen ruff check .adlc
uv run --project .adlc --frozen ruff format --check .adlc
```

Run ADLC type checking:

```bash
uv run --project .adlc --frozen mypy \
  .adlc/evidence.py \
  .adlc/lifecycle.py \
  .adlc/preflight.py \
  .adlc/adlc_config.py \
  .adlc/gitops.py
uv run --project .adlc --frozen mypy --config-file .adlc/pyproject.toml \
  .adlc/evidence.py .adlc/lifecycle.py .adlc/preflight.py .adlc/adlc_config.py \
  .adlc/gitops.py .adlc/asf_cli.py .adlc/risk.py .adlc/human.py
```

Required deterministic quality gates are executed through:

```bash
asf gate run RUN_ID [GATE_NAME ...]
```

`asf gate run` records the exact command, execution mode, timestamps, exit code,
output, `HEAD`, branch, working-tree status, and a deterministic working-tree
fingerprint. If `HEAD` or the fingerprint changes after execution, the gate is
stale and must be rerun before it can authorize lifecycle progression.

---

# CI

A consuming project receives:

```text
.github/workflows/adlc.yml
```

This workflow verifies the reusable ADLC infrastructure.

Product/application CI should remain separate and should be created or extended according to the application's technology and approved specification.

The ADLC must not assume that every application is a Python application.

---

# Canonical repository development

The canonical repository itself contains additional development infrastructure required to build and verify `adlc-bootstrap`.

Set up the canonical repository environment with:

```bash
uv sync --frozen --extra dev
```

Run bootstrap tests:

```bash
uv run --frozen pytest
```

Run all lint and format checks:

```bash
uv run --frozen ruff check .
uv run --frozen ruff format --check .
```

Run canonical type checking:

```bash
uv run --frozen mypy \
  src/adlc_bootstrap \
  src/asf \
  .adlc/evidence.py \
  .adlc/lifecycle.py \
  .adlc/preflight.py \
  .adlc/adlc_config.py \
  .adlc/gitops.py \
  .adlc/asf_cli.py \
  .adlc/risk.py \
  .adlc/human.py
```

Build the bootstrap package:

```bash
uv build
```

Test the CLIs:

```bash
uv run adlc-bootstrap --help
uv run --frozen asf --help
```

---

# Starting a development run

Once the ADLC is installed, the intended interaction is deliberately minimal.

For example:

```text
MedianView5 is a simple Python web application where a user uploads an image,
a fixed 3x3 median filter is applied, and the original and filtered images are
displayed side-by-side.
```

The ADLC should handle the reusable lifecycle itself rather than requiring the user to repeatedly restate instructions such as:

* start evidence capture;
* invoke `spec-it`;
* create a feature branch;
* invoke `test-it`;
* push the branch;
* create a pull request.

The user should normally need to intervene only for genuine human decisions such as:

* specification approval;
* remediation approval where appropriate;
* final review;
* merge;
* lesson promotion.

---

# Design principles

The ADLC follows several principles.

## Deterministic before agentic

Use deterministic software for operations that are:

* predictable;
* testable;
* repeatable;
* stateful;
* safety-critical.

Use AI skills primarily where judgement, interpretation, generation, or analysis is useful.

## Minimum sufficient specification

Specifications should be precise enough to remove important ambiguity and support objective verification, but should not invent unnecessary product requirements.

## Human-controlled promotion

Evidence and AI analysis may propose improvements.

They must not autonomously modify the ADLC.

## Evidence-driven ratchet

New controls, tests, skills, or automation should preferably be introduced in response to observed failures or repeated friction rather than speculative future requirements.

## Preserve working components

Existing working parts of the ADLC should remain unchanged unless there is evidence supporting a modification.

## Avoid unnecessary agentification

Do not introduce an AI agent when deterministic software, a reusable skill, or a simple human gate is sufficient.

---

# Current limitations

V0.6 intentionally does not provide:

* automatic ADLC upgrades;
* automatic conflict merging;
* automatic human review;
* automatic merge;
* autonomous ADLC self-modification;
* a database-backed evidence system;
* a dashboard;
* a general workflow engine;
* plugin management;
* dependency resolution between ADLC components.

`adlc-bootstrap upgrade` is deliberately not implemented yet.

The information recorded in `.adlc/install.json` is intended to support a future upgrade mechanism if real project usage demonstrates the need.

---

# Release policy

Canonical releases should use Git tags such as:

```text
v0.5.0
v0.6.0
v0.7.0
```

Consuming projects should normally install a tagged release rather than the current `master` branch.

Example:

```bash
uvx --from git+https://github.com/sia104/ADLC@v0.6.0 \
  adlc-bootstrap init my-project
```

This makes ADLC usage reproducible and allows development evidence to be associated with a specific workflow version.

---

# Goal

The long-term objective is not simply to automate software development.

The objective is to create an ADLC that becomes progressively:

* more reliable;
* more measurable;
* more reproducible;
* more reusable;
* more autonomous where evidence supports autonomy;
* easier for humans to supervise.

Each software project acts as an experiment that produces evidence for improving the development process itself.
