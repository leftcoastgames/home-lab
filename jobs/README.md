# jobs/

The lab-side deterministic jobs (the blueprint: `docs/git-tooling.md`).
Every job is the same skeleton:

    systemd timer (or scheduled workflow)
      -> script
           -> log to one place
           -> ntfy notification (severity-appropriate topic)
           -> healthchecks.io ping

`flock` around every script so two runs never collide; dry-run mode
for one to two weeks before enabling writes; the dead-man switch means
silence is itself an alert. Credentials are root-owned `600` env files
on the lab — nothing here carries values.

Planned (each lands as its own PR, dry-run first):

- `remediate.sh` — the watchdog's remediation ladder (blueprint Job 2)
- `lab-recovery.sh` — WoL + LUKS unlock state machine (Job 3; runs on
  the PC — the lab cannot recover itself)
- `mirror-staleness.sh` — gitea mirror freshness vs github HEAD
- `disk-guard.sh` — docker prune + df threshold alert
- `gickup/` — the metadata backup (issues, PRs, releases)
- `systemd/` — the timer + service units

The github-side jobs (automerge, dev-log compiler, secrets sweep,
stale branch cleanup, runner liveness) belong to the standards repo —
they are fleet machinery, not lab state.