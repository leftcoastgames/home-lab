# instructions.md — Agent Rules for home-lab

**mode: build**

class: infra

gates: tests stub(#1), map on, comments on, a11y stub(#2), credits on

The universal law lives in `AGENTS.md` (the shared standards file this
repo symlinks); this file adds the home-lab repo's specifics. The stub
issue numbers land at publish — #1 is the compose-config + smoke
harness, #2 the infra a11y hand-roll.

## Canon

- `docs/runbook.md` — the lab's operating manual: stacks, ownership,
  the deploy ritual, the secrets layout.
- `docs/git-tooling.md` — the automation blueprint; the deterministic
  jobs this repo builds ride it.
- The issue tracker — the active backlog.

## The check verb

    ./tools/check.sh

markdown lint, the docs map (`--check`), shell lint, the attribution
check (vacuous until `brand/` exists), the recon gate, and `bash -n`
over every tracked shell script. CI (`.github/workflows/ci.yml`) runs
the same steps plus the fleet's reusable workflows. `tests` stubs at
#1 (compose-config validation needs the runner/docker question
settled); `a11y` stubs at #2 (no UI surface exists — the hand-roll
lands with the first one).

## Repo-specific laws

- **Base + `.local`**: `infra/*/compose.yml` files are public-safe —
  services, images, volumes by name. Every environment-specific value
  (real hostnames, addresses, tokens) rides a git-ignored
  `*.local.yml` / `.env` synced through `~/projects/shared/home-lab/`
  (chmod 600). The `.example` files carry placeholder values only.
- **The recon gate**: no tailscale/LAN addresses and no real subdomains
  in any tracked file — `tools/recon_lint.py` fails the gate.
- **The server is deployed state**: edit the repo, deploy from it;
  never hand-edit server files without landing the change here first.
- **Stack ownership**: see `docs/runbook.md`'s ownership table — game
  content belongs to the game repos; this repo owns the serving layer.