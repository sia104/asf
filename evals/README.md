# Factory evals

`asf eval` runs the suite and compares it with `evals/baseline.json`. A result that
passed in the baseline and fails now is a regression, and a factory change with a
regression does not land (P7). `asf eval --update-baseline` records the new
results, but only when nothing regressed. The suite also runs nightly
(`.github/workflows/nightly-evals.yml`).

```sh
python3 evals/run_benchmarks.py --all                 # every benchmark and ablation
python3 evals/run_benchmarks.py --benchmark rest-todo --ablate holdouts --workdir /tmp/e
```

- **Benchmarks** (`evals/benchmarks/<name>/`): a spec, a plan, tasks, sealed holdouts
  and a reference solution. `cli-wordcount` is a CLI and `rest-todo` an HTTP API.
  Each one is built from `intake` to `closed` by the real `asf` core in a throwaway
  project: spec lint, plan check, the red check and sealing, gates, two review
  rounds, holdout evaluation (3×), the README test, a signed `asf land` with a merge
  commit, and `asf audit` with no gaps.
- **Ablations** remove one harness part (`gates`, `review`, `holdouts`, `readme`,
  `signing` or `human`) and pass only if the factory then blocks the run. They show
  that each part is load-bearing.
- The suite checks plumbing, not agents. Reference solutions stand in for the
  implementer, canned verdicts for the reviewers, and a fake `gh` for GitHub (CI is
  the project's tests on the pushed head). Specs for real agent runs (AC1: a web UI,
  a mobile screen and a bug fix) are in `evals/specs/`.
