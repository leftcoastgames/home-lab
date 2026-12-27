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

## 2026-12-26 — the draw-coach stack

- New stack: `infra/draw-coach` — a daily drawing-practice coach that
  pushes the day's assignment (warmup + the main drawabox slice + a
  50% rule prompt) to a phone through ntfy.sh at 19:00, walking the
  full drawabox curriculum (lessons 0-7 with the box, cylinder, wheel,
  and treasure chest challenges in their official slots; 154 days at
  the default pacing).
- One stdlib-plus-requests python file (`bot.py`), the plan as data
  (`curriculum.json`, `prompts.json`), state in the git-ignored
  `data/` mount. The container loops (`restart: unless-stopped`) and
  pings healthchecks.io after each push when a URL is configured. No
  `.local` layer needed — the topic (the only secret) rides
  `data/config.json`.
- Homework page counts verified 2026-12-26 against the drawabox.com
  lesson pages and community critique records; counts and pacing are
  data, editable without touching the bot.
- Runbook stack table, infra README, and the ownership map updated;
  PROJECT_MAP regenerated.
