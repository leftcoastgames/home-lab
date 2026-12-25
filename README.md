# home-lab

The home lab's system of record — the mail stack, git hosting, the
public edge, the CI runner fleet, and the box's own tooling, versioned
and deployed like any other repo in the fleet. The lab runs Debian
headless with docker compose everywhere; this repo is the source those
composes deploy from, never a mirror of hand-edited server files.

The operating manual: [docs/runbook.md](docs/runbook.md) — the bring-up contract, the gate included.

## Ownership map

- **home-lab** (this repo) — mail (dovecot + roundcube), gitea,
  portainer, the cloudflared edge, the nginx serving layer for the game
  sites, the box's own tooling, and `email-notifier`.
- **space-vector** — the hub and the game sites' content (its releases
  ship them; this repo owns the nginx shapes that serve them).
- **blackjacko** — the numero (bj21) deployment.
- **standards** — the actions-runner fleet compose and the fleet's
  deterministic git tooling.
- **left-coast-games-media-agent** — the media stack (postgres, redis,
  n8n, postiz, temporal) and its backup.
- **kotoralike** — the solidarity engine and its AI dev loop (never
  this repo).

## Layout

- `infra/<stack>/` — compose files; base files are public-safe, and
  every environment-specific value rides a git-ignored `.local` file
  synced through `~/projects/shared/` (see `docs/runbook.md`)
- `jobs/` — the lab-side deterministic jobs (watchdog remediation,
  recovery, mirror staleness, disk guard) with their systemd units
- `tools/` — the check gate: the vendored fleet auditors plus
  `recon_lint.py` (the topology leak gate)
- `docs/` — the memory bank: `runbook.md` (the operating manual),
  `git-tooling.md` (the automation blueprint), instructions /
  decisions / dev_log / ROADMAP

## Check

    ./tools/check.sh

lints the markdown, checks the docs map, lints the shell, verifies
attribution, and runs the recon gate — nothing tracked may carry a
tailscale/LAN address or a real subdomain.

## Credits

The composes, jobs, and docs here are the owner's own work. The fleet
auditors and deterministic git tooling come from
[standards](https://github.com/leftcoastgames/standards) — GPL-3.0-or-later.

## License

Code (scripts, compose, tooling): GPL-3.0-or-later — see
[`LICENSE`](LICENSE).