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
   `uv tool install --from ~/asf adlc-bootstrap` and
   `asf-skills install --factory-root ~/asf`.
5. Sign in Claude Code and Codex on the box. Runs wait for subscription windows
   to reset rather than using paid APIs.

The sealed store lives in `~/.asf/store/<project>/` on the box. Builder
sandboxes never mount it.
