# git-tooling.md — Home lab & GitHub maintenance tooling (deterministic)

Reference for the fleet automation stack designed 2026-12-21. Everything here is
plain scripts and schedules — no AI, no tokens, no judgment calls. The AI dev
loop for kotoralike is documented separately in `kotoralike-dev-tooling.md`.

---

## Environment

| Host | OS | Role |
|---|---|---|
| PC | Debian / KDE | Workstation. Runs anything needing LAN access (WoL, LUKS unlock, ssh remediation) or a desktop (OBS, games, agent windows) |
| Home lab | Debian, headless, ssh-only | Gitea pull-mirror fleet, self-hosted Actions runners (one per repo), nginx sites (space-vector ships to `/srv/web` — the copy IS the deploy), docker services, storage |
| GitHub | leftcoastgames, 15 public repos | Source of truth. Hosted runners are free on public repos and survive lab death |

**Notifications:** ntfy topics already land on the phone. Topic names are
credentials — an ntfy.sh topic is readable by anyone who knows its name —
so the real names ride shared/, never the repo (and the jobs reserve or
auth-gate their topics when they land). The topic split, by role:

- the alerts topic — high priority, something broke or acted (watchdog, recovery)
- the digest topic — low priority, daily/weekly summaries (dev-log compiler, prune report)
- a per-bot topic — AI window reports (see the other doc)

**Dead-man switch:** every scheduled job pings healthchecks.io (or equivalent)
on completion. Silence is an alert, not a state.

---

## The one architectural rule

Who runs a job depends on what must survive the lab dying:

| Job type | Where it runs | Why |
|---|---|---|
| Must fire when the lab is dead | GitHub-hosted Actions or the PC | Self-hosted runners die with the lab |
| Needs LAN access (WoL, LUKS unlock, ssh restart) | PC only | Nothing cloud-side can broadcast WoL |
| Needs lab-local state (docker, filesystem, nginx) | The lab, with a dead-man switch | Must be distinguishable from "lab is down" |

Every job gets the same skeleton:

```
systemd timer (or scheduled workflow)
  -> script
       -> log to one place
       -> ntfy notification (severity-appropriate topic)
       -> healthchecks.io ping (so not-reporting is itself an alert)
```

- `flock` around every script so two runs never collide.
- Dry-run mode first: log what it *would* do for one to two weeks before enabling writes.
- Squash merges everywhere so every change is one revertable commit.
- Root-owned `600` env files for credentials; nothing secret in any repo (leak gate applies).

---

## Job 1 — Dependabot automerge (zero rush)

Deterministic merge of dependency PRs when CI is green and the bump is safe.
Since the repos are public, hosted Actions can do the whole job for free and it
keeps working when the lab is down.

**The nightly candidate query** (runs anywhere `gh` has a token):

```bash
#!/usr/bin/env bash
set -euo pipefail
REPOS=("leftcoastgames/space-vector" "leftcoastgames/chess-the-rts")  # extend per repo

for repo in "${REPOS[@]}"; do
  gh pr list -R "$repo" --author app/dependabot \
    --json number,title,statusCheckRollup,mergeable,createdAt \
    --jq '.[] | select(
            .mergeable == "MERGEABLE"
            and ([.statusCheckRollup[]?.conclusion] | length > 0 and all(. == "SUCCESS"))
            and (now - (.createdAt | fromdateiso8601)) > 172800   # 48h minimum age
          ) | .number'
done
```

Three embedded rules:

1. **Minimum age (48h+).** "Zero rush" made mechanical — never merge a dependency
   published less than a couple of days ago, even if green. Cheap supply-chain buffer.
2. **Version gate.** Parse `from X to Y` out of the Dependabot title. Same-major
   bump -> merge. Major bump -> hold for review (or route to the AI reviewer per
   the other doc, if ever enabled).
3. **All checks SUCCESS.** `PENDING`/`FAILURE`/null conclusions fail the filter.

Merge with caps so a bad batch cannot cascade:

```bash
MAX_MERGES=5
for n in $candidates; do
  gh pr merge "$n" -R "$repo" --squash --delete-branch
done
```

**Alternative for repos with branch protection:** an Actions workflow using
`dependabot/fetch-metadata` + `gh pr merge --auto --squash` — GitHub merges the
instant checks pass, no polling. Requires required status checks configured
(free on public repos). The nightly script remains the fallback for repos
without protection.

**Self-hosted runner note:** the check gate already runs on the lab runners
(one per repo). A runner crash-looping (see the `/data` credential incident)
silently stalls every automerge candidate — which is why Job 6 (runner
liveness) exists.

---

## Job 2 — Website watchdog: detect -> notify -> remediate -> verify

Detection and remediation are separate scripts so a broken remediation can
never hide a broken site.

- **Detection:** Gatus (config-as-code YAML, fits the determinism preference) or
  Uptime Kuma (friendlier UI). Runs on the **PC** — never on the monitored box.
  Monitors the public URL plus the lab's ssh port.
- **Notification:** the alerts topic (ntfy), high priority. If the lab itself is the
  monitored thing, the alert leg must not depend on the lab (ntfy.sh cloud or
  Pushover fallback; self-hosted ntfy on the lab dies with the lab).
- **Remediation** (`remediate.sh`, invoked over ssh by the watcher), a
  deterministic ladder with a state file:

```text
failure_count >= 1   -> docker restart <service>
failure_count >= 2   -> docker compose restart <stack>
failure_count >= 3   -> restart nginx, then the container
failure_count >= 4   -> ROLLBACK (see below)
failure_count >= 5   -> ntfy action button: "Reboot lab? [Yes] [No]" — never auto-reboot
```

**Rollback rung (space-vector specific).** The release path copies builds into
the web root, so a bad deploy produces exactly the symptom restarts cannot fix.
Deploy workflow keeps `/srv/web/releases/<tag>/` + a `current` symlink; the
watchdog's rollback rung does `ln -sfn releases/<prev> current`.

**Maintenance mode:** the deploy workflow touches a flag file while releasing,
so deploys never page the phone. A snooze window, not permanent suppression.

**Self-monitoring:** the watchdog pings healthchecks.io. If the PC is off, the
dead-man switch fires instead — silence is still covered.

---

## Job 3 — Lab recovery: WoL + LUKS unlock from the PC

The lab's root disk is LUKS-encrypted; the PC holds the unlock capability over
ssh. If the lab power-cycles it sits waiting for a passphrase. The PC runs a
watcher that distinguishes three states and remediates each:

```
ping fails                        -> wakeonlan <mac>; wait 90s; recheck
ping OK, ssh 22 fails,
initramfs ssh (unlock port) OK    -> disk locked -> unlock (below); wait; recheck
ssh OK, health endpoint fails     -> hand off to Job 2 remediation ladder
```

**Prereqs on the lab:** `dropbear-initramfs` (ssh inside initramfs) and
Wake-on-LAN enabled in firmware. On Debian 13 the dropbear config, host
keys, and `authorized_keys` live in `/etc/dropbear/initramfs/` — the old
`/etc/dropbear-initramfs/` path is gone. The unlock rides dropbear's
default port 22; 2222 was the retired gitea ssh port, never dropbear's.
**The initramfs pins a static address:** the `IP=` line in
`/etc/initramfs-tools/initramfs.conf` must be re-pinned and
`update-initramfs -u -k all` re-run whenever the LAN addresses change —
the 2026-12-21/22 rotation updated the ssh configs but not this pin, and
the unlock sat dark for nine days until the freeze recovery found it.

**The unlock:**

```bash
echo "$LUKS_PASS" | ssh unlock-server cryptroot-unlock
```

- `$LUKS_PASS` lives in a root-owned `600` env file on the PC only. It must
  never touch any repo, backup, or dotfile that syncs. (The crown-jewel
  credential — the leak gate starts here.)
- **Intentional-shutdown guard:** the watcher pushes ntfy with action buttons —
  "Lab is down — bring back up? [Yes] [Snooze]" — auto-yes after a grace period.
  Planned maintenance does not trigger a tug-of-war.
- Run as a systemd timer every 5 minutes, `Persistent=true`, under `flock`.
- **Operating reality (2026-12-30 ruling):** the workstation is always off
  when the owner is away — this watcher covers at-home recovery only, never
  the away case. Away resilience is the cloud failover wave (see ROADMAP):
  mirror the lab in the cloud, shift public traffic there during lab death,
  keep the lab authoritative with private services on tailscale. A
  mini-watcher (Pi/router) or clevis + Tang trades that for an always-on
  unlock oracle — declined for now.

---

## Job 4 — Weekly dev-log compiler

You already write dev logs by hand (D-numbers). This tool only assembles the
raw material. Pure read-only API work -> runs as a **hosted scheduled workflow**
(free, survives lab death). Friday 17:00 feels right for a Sunday writer.

```bash
SINCE=$(date -d '7 days ago' --iso-8601)
for repo in $(gh repo list leftcoastgames --limit 100 --json name -q '.[].name'); do
  echo "## $repo"
  gh api "repos/leftcoastgames/$repo/commits?since=$SINCE" \
    --jq '.[] | select(.commit.author.email == "corey@dunaway.io")
          | "- " + (.commit.message | split("\n")[0])'
  # plus: merged PRs, closed issues, new tags/releases
done
```

- Group by repo, then by conventional-commit prefix (`feat/fix/ci/docs/standards`)
  — commit discipline already makes this grouping clean.
- Fold in dependabot merges logged by Job 1 (cross-referencing what the fleet merged).
- Write `devlog-draft-<YYYY-Www>.md`, then the digest topic (ntfy): "Draft ready:
  23 commits across 6 repos, 2 PRs merged" with a click-through link.
- A reminder without a draft is a nag; a draft is a starting point.

Verified live on 2026-12-21: week of Dec 14–20 showed ~10 commits in
left-coast-games-media-agent (runbook, runner mount, tracker migration) and ~10
in chess-the-rts (godot watcher, setup-node 6->7 merge). The query works.

---

## Fleet jobs (backlog, in priority order)

- [ ] **Runner liveness watchdog** — highest-value alert not yet built. Weekly
  job: `gh api repos/*/actions/runners` for offline runners + last-run age per
  repo; the alerts topic (ntfy) on any offline runner. Self-hosted runners fail
  silently (the credential-persistence crash-loop proved it).
- [ ] **Metadata backup** — the Gitea pull-mirror fleet captures git objects
  only; issues, PRs, releases exist nowhere else. `gickup` on a timer exports
  them to the lab; restic/borg covers the lab itself. The ROADMAP trackers are
  load-bearing.
- [ ] **Mirror staleness check** — Gitea pull mirrors can silently stop
  syncing. Timer compares mirror `updated_at` against GitHub HEAD; alert on drift.
- [ ] **Fleet-wide secrets sweep** — scheduled `gitleaks` across all 15 repos,
  complementing the CI leak gate (catches history, not just diffs).
- [ ] **Disk guard** — weekly `docker system prune` + df threshold alert via
  the alerts topic (ntfy). Full disks are the classic self-hosted-runner killer.
- [ ] **Stale branch cleanup** — delete branches whose PRs merged > N days ago.
  Squash-merge habit makes this safe.

---

## Operating rules (all jobs)

1. Deterministic first: if a decision can be a rule, it is a rule. (AI exists
   only in the kotoralike loop and never holds a merge button.)
2. The script holds the buttons; the agent/tool only produces verdicts or patches.
3. Dry-run before write. Log before notify. Notify before act (except where
   silence is the emergency).
4. One notification channel (ntfy topics), one scheduler (systemd timers /
   scheduled workflows), one dead-man switch service.
5. Every merge is squash; every state file lives beside the script that owns it;
   every credential is a root-owned 600 env file, never a repo.
