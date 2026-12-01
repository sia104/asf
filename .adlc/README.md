# The asf core

This directory is the deterministic core of ASF. `asf init` installs it into every
project built with ASF. It is plain Python (standard library only), and it is the
only writer of run state. Agents run `asf`; they never edit these files. Every
change here is high risk.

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
