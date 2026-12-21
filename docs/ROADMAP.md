# Roadmap

The dev flow (AGENTS.md §7) is a one-way street: brainstorm docs
(unstandardized, kebab-case, made as needed) → this file (the
standardized map) → feature issues (the atoms) → a feature branch
(`standards/tools/pr.sh start <issue>` names and links it) → PR
(the flow gate) → main.

Issues are the atoms; this file is the map. Every unchecked Now/Next
line carries its issue — `(#N)` — and health.sh fails a line whose
issue is missing or closed. When the closing PR merges, the line
checks off (`[x]`) in that same PR. Later is the unenforced parking
lot: prose allowed, issue refs optional.

## Now

<!-- - [ ] the thing in flight (#N) -->
<!-- - [ ] the remaining wave: migrating the docker-run holdouts (gitea, portainer, the game webs) onto their composes, in a maintenance window -->
<!-- done 2026-12-21: the knkn web dir torn down on the lab -->

## Next

<!-- - [ ] jobs/: the website watchdog + remediation ladder (git-tooling Job 2) -->
<!-- - [ ] jobs/: lab recovery — WoL + LUKS unlock from the PC (git-tooling Job 3) -->
<!-- - [ ] the knkn web teardown on the lab (retired; kon-kon replaced it) -->

## Later

The git-tooling backlog, in the blueprint's priority order: metadata
backup (gickup — issues, PRs, releases exist nowhere but github
today), the mirror staleness check, the fleet-wide secrets sweep, the
disk guard, and stale branch cleanup. Plus the async secret relay:
machines passing secrets machine-to-machine with the lab as the relay
(the shared-folder rsync is the near-term shape; the relay makes it
push-based). otis needs a cleanup ruling — an old project, retire or
revive.