# Benchmark spec: fix a bug in an existing repository

Goal: show that ASF fixes a real bug without regressions (AC1). Start from any small
open-source CLI with a test suite. Seed one bug by changing an off-by-one boundary
in a function the tests cover, and commit the bug to the base branch. Then run
`asf-build` with this request: "Fix: items on the last page are missing."

## Requirements

- REQ-1: When the last page holds fewer items than the page size, the CLI shall still show those items.
- REQ-2: The CLI shall pass its existing test suite unchanged.
- REQ-3: The fix shall add a regression test that fails before the fix and passes after it.
