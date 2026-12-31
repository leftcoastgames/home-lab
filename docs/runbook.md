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
| mail | dovecot, roundcube | home-lab | `infra/mail` |
| gitea | the private git mirror | home-lab | `infra/gitea` |
| portainer | container management UI | home-lab | `infra/portainer` |
| box | the mail receiver | home-lab | `infra/box` |
| email-notifier | the IMAP watch script | home-lab | `infra/email-notifier` |
| draw-coach | the daily drawing-practice pinger | home-lab | `infra/draw-coach` |
| game webs | nginx per game + the hub | nginx layer: home-lab; content: space-vector (hub et al), blackjacko (numero) | `infra/web/games.yml` |
| media | postgres, redis, n8n, postiz, temporal + ui | left-coast-games-media-agent | their repo |
| runners | one self-hosted runner per repo (13) | standards | their repo |

Retired: the knkn web deployment and kon-kon (deleted outright,
2026-12-28) — server-side teardown pending. otis is an old project
awaiting a cleanup ruling.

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

## Lab recovery (LUKS + dropbear)

The lab's root disk is LUKS-encrypted: every power cycle waits at the
unlock prompt. The initramfs ssh responder (dropbear) answers the fleet
machines (`ssh unlock-server`, port 22), then `cryptroot-unlock` takes
the passphrase. The console fallback is monitor + keyboard at the box.

Two coupling rules keep that path alive:

- The initramfs pins a static address (`IP=` in
  `/etc/initramfs-tools/initramfs.conf`). Re-pin it and rebuild
  (`update-initramfs -u -k all`) whenever the LAN addresses rotate —
  the address rotation of 2026-12-21/22 missed it and the unlock sat
  dark until the 2026-12-26 freeze forced the discovery.
- The runtime watchdog (30s) converts kernel hangs into automatic
  reboots, which land in the unlock prompt — a freeze now ends at a
  place recovery can reach.

The workstation-side watcher (Job 3) covers at-home recovery only; the
away case is the cloud failover wave (ROADMAP, decisions 2026-12-30).
Concrete addresses, MACs, serials, and the incident records ride
`shared/`, never this file.