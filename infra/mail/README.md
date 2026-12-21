# mail

Dovecot (IMAP) + Roundcube (webmail) for the fleet's mailbox. The
Maildir lives in the box stack's volume; email-notifier watches it.

## Files

| file | purpose |
|---|---|
| `compose.yml` | the stack: dovecot (build) + roundcube |
| `Dockerfile` | `alpine` + dovecot; COPYs the users file into the image |
| `dovecot/dovecot.conf` | imap on 143, maildir at `/var/mail/Maildir` |
| `dovecot/users.example` | the users schema — the real file rides shared/ |
| `brevo-smtp.php.example` + `custom.config.php.example` | the roundcube relay overrides — real files ride shared/ |

## The shared layer (before you build)

The users file is baked into the dovecot image at **build** time, so
the real files must exist before `docker compose build`:

- `dovecot/users` (chmod 600 — PLAIN passwords today; CRYPT is the
  upgrade path via `doveadm pw -s CRYPT`)
- `brevo-smtp.php` (the Brevo relay credentials)
- `custom.config.php` (roundcube `smtp_host` / `smtp_user` / `smtp_pass`)
- `.env`: `RC_DEFAULT_USER`, `RC_SMTP_SERVER`

## Deploy

```bash
docker compose build
docker compose up -d
```

Dovecot serves IMAP on 143 inside the web network; roundcube answers
on 80 behind the tunnel. The Maildir is the box stack's volume — the
receiver writes it, dovecot serves it, email-notifier watches it.

## Audit notes

- `auth_verbose_passwords = yes` logs passwords on auth failures —
  flip to `no` in a maintenance window (flagged in the audit report).