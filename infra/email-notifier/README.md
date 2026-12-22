# email-notifier

Part of the [home-lab](https://github.com/leftcoastgames/home-lab)
stack: watches a Dovecot Maildir and pushes a notification to a phone
through the free [ntfy.sh](https://ntfy.sh) REST API whenever a new
message appears. The Maildir mounts **read-only**, so the program can
never modify mail. One file of stdlib Python plus `requests` — no
framework, no daemon machinery, one JSON config surface.

## Files

| file | purpose |
|---|---|
| `email_notifier.py` | the whole program (Python stdlib + `requests`) |
| `config.example.json` | template for `data/config.json` |
| `Dockerfile` | `python:3.13-slim` + `requests`, runs as a non-root user |
| `compose.yml` + `.env.example` | the stack: mounts the Maildir read-only + `./data` |
| `data/config.json` | real settings (never committed, `chmod 600`) |
| `data/state.json` | processed message filenames (survives reboots) |
| `data/notifications.csv` | permanent log of every notification sent |
| `data/monitor.log` | text log |

## Deploy

```bash
cp .env.example .env                       # set BOX_MAILDATA_PATH to the Maildir root
mkdir -p data
cp config.example.json data/config.json    # set ntfy_topic to a long random string!
chmod 600 data/config.json
docker compose up -d --build
```

The container appears in Portainer as `email-notifier`. The real `.env`
and `data/config.json` never enter git — on the fleet machines they
ride `~/projects/shared/home-lab/` (chmod 600).

## Phone

Install the ntfy app (Play Store / App Store), then subscribe to the
topic from `data/config.json`. The topic name is the only secret —
treat it like a password.

## Command line

```bash
python email_notifier.py --help
```

Flags: `--once`, `--console`, `--test`, `--bootstrap`, `--config PATH`,
`--maildir PATH`, `--interval N`.

## License

GPL-3.0-or-later — see the repo's [`LICENSE`](../../LICENSE).
