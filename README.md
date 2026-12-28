# home-lab

The home lab's system of record: the mail stack, git hosting, the
public edge, the CI runner fleet, and the box's own tooling, versioned
and deployed like any other repo in the fleet. The lab runs Debian
headless with docker compose everywhere; this repo is the source those
composes deploy from, never a mirror of hand-edited server files.

[![Documentation Status](https://readthedocs.org/projects/home-lab/badge/?version=latest)](https://home-lab.readthedocs.io/en/latest/)

The operating manual: [docs/runbook.md](docs/runbook.md) (the bring-up
contract, the gate included); the ownership map across the fleet's
repos lives in its first section.

Status: infrastructure

## CI/CD

<!-- Put the exact commands to CI/CD the repo here. -->

    ./tools/check.sh

Lints the markdown, checks the docs map, lints the shell, verifies
attribution, and runs the recon gate: nothing tracked may carry a
tailscale/LAN address or a real subdomain.

## Usage

- `infra/<stack>/`: compose files; base files are public-safe, and
  every environment-specific value lives in a git-ignored `.local`
  file synced through `~/projects/shared/` (see the runbook)
- `jobs/`: the lab-side deterministic jobs (watchdog remediation,
  recovery, mirror staleness, disk guard) with their systemd units
- `tools/`: the check gate: the vendored fleet auditors plus
  `recon_lint.py` (the topology leak gate)
- `docs/`: the memory bank: `runbook.md` (the operating manual),
  `git-tooling.md` (the automation blueprint), instructions /
  decisions / dev_log / ROADMAP

## Credits

Third-party assets keep their own license (documented in LICENSE.ASSETS).

AI tooling: [GLM](https://z.ai) by z-ai: code and tooling assistance throughout.

## Licenses

All code is GPL-3.0-or-later.  All creative work made by LCG is CC-BY-SA-4.0.