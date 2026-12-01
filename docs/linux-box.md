# The Linux box (unattended runs)

The Linux box runs unattended Build and Lab work (§5, §6.2). It is always on,
and the Mac reaches it over Tailscale through a T3 Code environment link.

## Set up (once)

1. Use Ubuntu 24.04 or Debian 12 with `git`, `uv`, `gh`, `gitleaks`, `semgrep` and
   `bubblewrap` (`sudo apt install bubblewrap`). On Ubuntu 24.04, allow
   unprivileged user namespaces for bubblewrap:
   `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0`. To keep it
   after a reboot, put it in `/etc/sysctl.d/60-bwrap.conf`.
2. Install Tailscale and join the same tailnet as the Mac.
3. Install T3 Code's server as a user service (`t3code.service`). Then link it
   from the Mac: T3 Code → Settings → Labs → Linked environments.
4. `git clone https://github.com/sia104/asf ~/asf`, then
   `uv tool install --from ~/asf asf` and
   `asf-skills install --factory-root ~/asf`.
5. Sign in Claude Code and Codex on the box. Runs wait for subscription windows
   to reset rather than using paid APIs.

The sealed store lives in `~/.asf/store/<project>/` on the box. Builder
sandboxes never mount it.

## Running builders in the sandbox

On the box, every builder runs through `asf sandbox exec RUN -- <command>`. A
headless agent looks like this, for example:

```sh
asf sandbox exec RUN -- claude -p "Use asf-implement for task T1 of RUN"
asf sandbox exec RUN -- codex exec --sandbox danger-full-access "Use asf-implement for task T2 of RUN"
```

Codex's own Linux sandbox also uses bubblewrap. It cannot create user namespaces
inside ASF's sandbox, so it falls back to read-only. Inside `asf sandbox exec`,
turn Codex's sandbox off as shown above, because ASF's bubblewrap is the boundary.
A read-only Codex is fine for reviewers.

Verified on the box (Ubuntu 26.04, bubblewrap 0.11.1):
- writes to the worktree succeed;
- writing `.asf/quality-gates.json` or `CONSTITUTION.md` fails with "Read-only file system";
- `~/.config/gh`, `~/.ssh` and `~/.asf` appear empty;
- `claude -p` and `codex exec` both answer inside the sandbox;
- the run records `execution.sandbox: true`.

Each host that runs `asf land` needs a Git identity (`git config --global
user.name/user.email`) and its own key from `asf keys init --write`, added to
`.asf/allowed_signers` through a PR.

The first call marks the run `execution.sandbox`, which is allowed only before
`building`. With sealed holdouts the run is then `holdout: sealed`, and a
high-tier change can land after a passing `asf holdout eval`. Inside the sandbox
the worktree is writable. Read-only: `.asf/` (the core, its evidence and the
project's ASF configuration), `.github/`, the spec, the acceptance tests,
`CONSTITUTION.md` and `AGENTS.md`. The
sealed store (`~/.asf/store`) and the Git, GitHub, SSH and GPG credentials are
hidden. `asf` itself (gates, review records, land) runs outside the sandbox, as
the parent. The tamper suite (`.asf/tests/test_sandbox.py`) checks all of this in
CI's `sandbox` job.

Agents keep network access, because they need their APIs. Restrict egress to an
allowlist with the host firewall (for example nftables, allowing only the
Anthropic, OpenAI and GitHub endpoints). Use `--no-network` for builders that
need none.

