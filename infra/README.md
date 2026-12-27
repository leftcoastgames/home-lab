# infra/

One directory per stack the home-lab repo owns. The law:

- `compose.yml` (base) is public-safe: services, images, volumes by
  name — no addresses, no real hostnames, no tokens.
- Environment-specific values ride `compose.local.yml` / `.env` —
  git-ignored, synced through `~/projects/shared/home-lab/`.
- `*.example` files document the `.local` schema with placeholders.
- Deploy from the repo (see `docs/runbook.md`, the deploy ritual); the
  lab is deployed state, never the source.

Stacks: `web` (site + edge + the game-web nginx layer), `email-notifier`,
`draw-coach`, `box`, `mail`, `gitea`, `portainer` — all harvested except
`draw-coach`, the one authored here. The media stack and the runner
fleet live in their own repos (media-agent, standards).