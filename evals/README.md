# Factory evals

`run_cli_benchmark.py` is the step-2 end-to-end benchmark (§13). It builds the
word-count CLI in `cli-wordcount/` through every Build stage in a throwaway
project with a local `origin`, from `intake` to `closed`, using the real `asf` core:

```sh
python3 evals/run_cli_benchmark.py            # prints a JSON summary, exit 0 on success
python3 evals/run_cli_benchmark.py --workdir /tmp/asf-eval   # keep the project
```

It checks the factory's plumbing, not an agent. The reference solution stands in
for the implementer, canned verdicts stand in for the Codex reviewer, and a fake
`gh` stands in for GitHub. The fake `gh` reports CI by running the project's tests,
and merges by fast-forwarding `origin/master`. The script answers the human's
challenge for the go and the merge on a pseudo-terminal. A real agent run uses the
`asf-build` skill with the same commands. `tests/test_evals.py` runs this benchmark
in CI.
