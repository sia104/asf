# The asf core

This directory holds everything ASF keeps in a project. Most of it is the
deterministic core: plain Python (standard library only), and the only writer of
run state. `asf init` installs it into every project built with ASF. Agents run
`asf`; they never edit these files, and every change here is high risk.
`WORKFLOW.md`, `allowed_signers` and `proposals/` belong to the project, and
`asf init` never copies the factory's versions of them.

| Module | What it owns |
| --- | --- |
| `asf_cli.py` | the `asf` command line |
| `evidence.py` | runs, the hash-chained ledger, executed gates, transition guards, reviews, bounds |
| `lifecycle.py` | the §8 state machine |
| `preflight.py` | repository checks and quality-gate weakening against the base branch |
| `risk.py`, `workflow_config.py` | risk tiers and cost controls from `.asf/WORKFLOW.md` |
| `constitution.py` | `CONSTITUTION.md` parsing and weakening checks |
| `plan_check.py`, `tasks.py` | spec lint, plan check and task sub-states |
| `holdouts.py`, `sandbox.py` | sealed holdouts, their evaluation and the bubblewrap builder sandbox |
| `review_rules.py`, `landing.py`, `attest.py` | review rounds, `asf land`, signed attestations and `asf audit` |
| `governance.py`, `release.py`, `lab.py`, `factory_eval.py` | README tests, branch protection, the lesson loop, release status, Lab mode and `asf eval` |
| `project_gates.py`, `external_skills.py` | a project's gates and pinned external skills |
| `human.py` | the terminal challenge for human decisions |
| `defaults/` | the bundled WORKFLOW.md, PLAN.md template and inherited constitution digests |
| `quality-gates.json`, `config.json` | the required gates and the base branch |
| `evidence/` | run ledgers, lessons and eval archives (git-ignored, never committed) |

See the [repository README](../README.md) for how ASF works, and
[QUICKSTART.md](../QUICKSTART.md) to use it.
