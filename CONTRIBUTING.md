# Contributing to home-lab

The fleet contributor guide lives in the standards repo and applies here
unchanged:
[standards/templates/CONTRIBUTING.md](https://github.com/leftcoastgames/standards/blob/main/templates/CONTRIBUTING.md).

Short version: home-lab is **infra** — compose, nginx shapes, and the
lab's deterministic jobs. Ride a feature branch, use conventional
commits, no secrets, and nothing topology-shaped (addresses, real
hostnames) in any tracked file — `tools/recon_lint.py` enforces it.

Repo specifics:

- **Class**: infra — the gate is the leak scan, the conformance check
  (CI), and `./tools/check.sh` (markdown lint, docs map, shell lint,
  attribution, recon gate).
- **Secrets**: `~/projects/shared/home-lab/` over tailscale, chmod 600;
  the repo carries `.example` schemas only.
- **The server is deployed state**: change the repo, deploy from it —
  never hand-edit server files without landing the change here first.