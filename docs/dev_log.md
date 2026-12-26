# dev_log.md — home-lab

Append-only. Dated entries: what changed and why — evidence, not law.

## 2026-12-21 — the repo is born; the first harvest

- home-lab created as the fleet's infra repo: mail (dovecot +
  roundcube), gitea, portainer, the web/edge stack, the box mail
  receiver, the game-web nginx serving layer, the email-notifier
  showpiece, and the jobs/ home for the git-tooling blueprint's
  lab-side work.
- Harvested from the live lab: web (site + cloudflared), email-notifier,
  box, gitea, portainer, mail, the game-web nginx layer. Three
  docker-run holdouts (gitea, portainer, the eight game webs) were
  rebuilt into compose from the inspect data — the server-side
  migration (compose up replacing the bare containers) is a later
  maintenance wave.
- Secrets moved to `~/projects/shared/home-lab/` (chmod 600): box.env
  (INBOX_SECRET — was hardcoded in the live compose), web.env (the
  tunnel token), mail/dovecot/users (PLAIN passwords — the audit
  should push CRYPT), mail/brevo-smtp.php + custom.config.php (the
  Brevo relay creds).
- knkn's web dir torn down on the lab (kon-kon replaced it; no
  container served it).
- The audit follow-ups: the Brevo relay key rotated 2026-12-26.
  The new key lives in both relay files (brevo-smtp.php and
  custom.config.php, parity verified by hash), roundcube was
  recreated, the old key is revoked in Brevo, and the test mail went
  through and arrived (it had transited a session log during the
  harvest scan); dovecot still upgrades the users file to CRYPT
  schemes and drops `auth_verbose_passwords` (both flagged in
  `infra/mail/README.md`).
