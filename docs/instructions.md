# instructions.md — Agent Rules for home-lab

class: infrastructure

gates: tests on, map on, comments on, a11y on, credits on

Ruling 2026-12-28 (#2): the markdown a11y rules (tools/markdown_lint.py:
image alt text, heading order) are the a11y auditor while the docs are
this repo's only first-party artifact; axe joins when the first
first-party web surface lands in this tree.

The universal law lives in `AGENTS.md` (the shared standards file this
repo symlinks); this file adds the home-lab repo's specifics.

## Canon

- `docs/runbook.md` — the lab's operating manual: stacks, ownership,
  the deploy ritual, the secrets layout.
- `docs/git-tooling.md` — the automation blueprint; the deterministic
  jobs this repo builds ride it.
- The issue tracker — the active backlog.

## The check verb

    ./tools/check.sh

markdown lint, the docs map (`--check`), shell lint, the attribution
check (vacuous until `brand/` exists), the recon gate, `bash -n` over
every tracked shell script, and `docker compose config` over every
compose file in `infra/` (the tests gate: plain config where the stack
needs no secrets, interpolated against the stack's `.env.example` where
it carries real placeholders, `--no-interpolate` for the stacks whose
required vars live in the server `.env`). CI (`.github/workflows/ci.yml`)
runs the same steps plus the fleet's reusable workflows.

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