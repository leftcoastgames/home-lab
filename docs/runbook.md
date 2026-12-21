# runbook.md — the home lab operating manual

The lab is a Debian box, headless and ssh-only (`ssh server` from the
fleet machines over tailscale). Docker compose is the runtime; state
lives on the encrypted data mount; the public edge is a Cloudflare
tunnel. This runbook is sanitized by law: addresses and real hostnames
ride the `.local` layer (see below), never this file.

## Stacks and ownership

| stack | runs | owner | repo home |
|:---|:---|:---|:---|
| web | the root site + the cloudflared edge | home-lab | `infra/web` |
| mail | dovecot, roundcube | home-lab | `infra/mail` (harvest pending) |
| gitea | the private git mirror | home-lab | `infra/gitea` (harvest pending) |
| portainer | container management UI | home-lab | `infra/portainer` (harvest pending) |
| box | the box's own service | home-lab | `infra/box` (harvest pending) |
| email-notifier | the IMAP watch script | home-lab | `infra/email-notifier` |
| game webs | nginx per game + the hub | nginx layer: home-lab; content: space-vector (hub et al), blackjacko (numero) | `infra/web` (harvest pending) |
| media | postgres, redis, n8n, postiz, temporal + ui | left-coast-games-media-agent | their repo |
| runners | one self-hosted runner per repo (15) | standards | their repo |

Retired: the knkn web deployment (kon-kon replaced it) — server-side
teardown pending. otis is an old project awaiting a cleanup ruling.

## Secrets and the `.local` layer

Three data classes, three homes:

1. **Secrets** (tokens, passwords, tunnel credentials): never in any
   repo. Root-owned `600` env files on the lab, plus
   `~/projects/shared/home-lab/` (chmod 600) on the fleet machines —
   `shared/` rides tailscale via `sync.sh`; it is the distribution
   mechanism, not a backup.
2. **Topology** (addresses, real hostnames, the ingress map): out of
   the public repo. `infra/*/*.local.yml` and `.env` files carry them;
   the `.local.example` files carry placeholder shapes.
3. **Structure**: this repo — the composes, the shapes, the scripts.

## Deploy ritual (per stack)

1. `./tools/check.sh` green.
2. rsync the base from the repo + the `.local` layer from
   `shared/home-lab/` onto the lab.
3. `docker compose -f compose.yml -f compose.local.yml up -d <stack>`
   (`--dry-run` first whenever the target changed).
4. Verify: containers healthy, the public surface answers.
5. The data mount's restic backups keep running regardless — git backs
   up intent, restic backs up state.