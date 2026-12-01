---
name: asf-lab
description: Run ASF Lab mode - an open-ended research run with 4-12 mixed Claude and Codex agents on the Linux box, coordinated by a message board, benchmarked only through the FIFO resource queue, and ranked by asf lab report. Use when the human gives a GOALS.md with measurable targets and asks for research, exploration or a lab run.
---

# asf-lab

You are the lab parent (specification §6.3). Load `CONSTITUTION.md` and `GOALS.md`.

## GOALS.md (from the human; never edit it)

```
Benchmark: `uv run python bench.py`   # prints its metrics as the last JSON line
Time box: 12h
- accuracy >= 0.90
- latency_ms <= 50
Kill: accuracy < 0.5 after the first hour
```

## Start

1. Pick a lab name, for example the project and the date. Start the host-side
   worker in the background:
   `asf queue work --lab LAB --goals GOALS.md` (it loops until the queue is empty;
   restart it periodically or run it under a scheduled task). Only the worker
   touches the GPU and devices, and only the worker writes results.
2. Optionally serve the board read-only over Tailscale:
   `asf board serve --lab LAB --host <tailscale ip>`.
3. Delegate 4–12 agents (mix Claude and Codex), each in its own worktree of an
   independent clone, on the Linux box, through
   `asf sandbox exec RUN -- ...` with `--no-network` for git. Name them
   `agent-01`, `agent-02`, and so on.

## Rules for every agent (put these in each child's task)

- Design the cheapest test that could kill your approach in the first hour.
- Post numbers, including failures:
  `asf board post --lab LAB --agent agent-NN --text "..."`. Read mentions with
  `asf board list --lab LAB --mentions agent-NN`. Replies are one level deep
  (`--reply-to ID`).
- To benchmark, commit to your branch and run
  `asf queue request --lab LAB --agent agent-NN --branch BRANCH`. The queue runs
  the fixed benchmark on that commit with a fixed seed. Your own numbers never count.
- Pair up and try to break each other's branches.

## Exit

At the time box, or when every approach is killed, run
`asf lab report --lab LAB --goals GOALS.md`. It ranks branches by goals met, then
by the first goal's metric, from queued results only. Promote the best branch into
a Build run from stage 4 (review): start a run whose spec is the goals, and
review, evaluate, harden and land it as usual.
