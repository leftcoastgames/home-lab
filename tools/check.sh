#!/usr/bin/env bash
# check.sh — home-lab's one check verb (AGENTS.md §3)
# Produces: a green/red gate verdict over the markdown, the docs map,
#           the shell, attribution, the topology leak gate, and the composes.
# Consumes: the repo tree, the vendored auditors in tools/, and docker
#           compose for the tests gate's config leg.
set -euo pipefail
cd "$(dirname "$0")/.."

# The a11y leg: the markdown a11y rules (image alt text, heading order)
# are the auditor until a first-party web surface lands (issue #2).
python3 tools/markdown_lint.py
python3 tools/docs_map.py --check
python3 tools/shell_lint.py
python3 tools/asset_attribution_check.py
python3 tools/recon_lint.py
find . -name '*.sh' -not -path './.git/*' -exec bash -n {} \;
# The tests gate (issue #1): every compose file validates under docker
# compose config, tiered by what each stack can honestly validate here.
# Full validation where the stack carries no variables.
for f in infra/draw-coach/compose.yml infra/portainer/compose.yml; do
    docker compose -f "$f" config --quiet
done
# Interpolated against the example env where it carries real placeholders.
docker compose -f infra/vaultwarden/compose.yml --env-file infra/vaultwarden/.env.example config --quiet
docker compose -f infra/web/compose.yml --env-file infra/web/.env.example config --quiet
# The override schema validates layered onto its base (standalone it is a fragment).
docker compose -f infra/web/compose.yml -f infra/web/compose.local.example.yml --env-file infra/web/.env.example config --quiet
# Secret-dependent stacks: ${VAR:?} rejects the empty placeholders in their
# example envs (mail carries no example at all), so they validate without
# interpolation; the full interpolated check runs on the server at deploy.
for f in infra/box/compose.yml infra/email-notifier/compose.yml infra/gitea/compose.yml infra/mail/compose.yml; do
    docker compose -f "$f" config --no-interpolate --quiet
done
echo 'check: green'