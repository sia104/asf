---
name: asf-release
description: Run ASF Release mode - collect the release state, ask at most 4 questions in one batch, then build, upload, sync metadata and submit through the release CLIs without further interruption. Use when the human asks to release, publish or ship a version of a project built with ASF.
---

# asf-release

You are the parent of a release (specification §6.5). Load `CONSTITUTION.md`.
Anything public-facing is high tier.

## 1. Collect state (no questions yet)

- `asf release status` gives the last tag, the commits since then, whether each
  merge has a signed attestation (`asf audit`), and the open runs.
- Check what is live: the store or registry status (`asc`, `gplay`, `eas`,
  `npm view`, `uv publish --dry-run`, `gh release list`).
- Refuse to release if `asf audit` reports gaps or CI is red on the release
  commit. Escalate instead.

## 2. Ask at most 4 questions, in one batch (A4)

Version, release notes (draft them from `asf release status`), which assets, and
scope (which platforms or tracks). Write the answers to `release/<version>.md`.

## 3. Run unattended

- Version and changelog changes go through a Build run, so they land with
  `asf land`.
- Then tag (`git tag -s v<version>`), build, upload, sync metadata and submit with
  the release CLIs: `eas`, `asc`, `gplay`, `xcodebuild`, `uv publish`, `npm
  publish`, `gh release create` or deploy CLIs. Credentials stay on the host (A13).
  Never print them.
- Stop only for P5 reasons (A5): an irreversible step outside the agreed scope,
  secrets, a bound, or a broken state. Otherwise rule (`asf ruling record`) and
  continue.

## 4. Dry run (AC7)

With `--dry-run`, or against a test store or registry (TestFlight internal, Play
internal track, TestPyPI), run every step with the CLI's dry-run or test target,
and report what would have shipped.
