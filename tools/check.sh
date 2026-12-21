#!/usr/bin/env bash
# check.sh — home-lab's one check verb (AGENTS.md §3)
# Produces: a green/red gate verdict over the markdown, the docs map,
#           the shell, attribution, and the topology leak gate.
# Consumes: the repo tree and the vendored auditors in tools/.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 tools/markdown_lint.py
python3 tools/docs_map.py --check
python3 tools/shell_lint.py
python3 tools/asset_attribution_check.py
python3 tools/recon_lint.py
find . -name '*.sh' -not -path './.git/*' -exec bash -n {} \;
echo 'check: green'