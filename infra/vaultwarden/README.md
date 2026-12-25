# vaultwarden — parked

The deferred Vaultwarden service (media-agent#17's P2 list) parks here:
`compose.yml` + `.env.example`, harvested from the server bring-up
session (2026-12-24). **Deferred — not deployed.** When scheduled:
follow `docs/runbook.md`'s service ritual (a passing gate between
steps), wire the tunnel hostname in the Cloudflare dashboard, and add
the volumes to the backup posture in `infra/backup/`.
