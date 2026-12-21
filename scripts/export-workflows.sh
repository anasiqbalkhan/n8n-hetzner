#!/usr/bin/env bash
# Re-export all n8n workflows into workflows/, redact literal secrets, then show the diff.
# Usage (on the server): /opt/n8n-hetzner/scripts/export-workflows.sh && cd /opt/n8n-hetzner && git add -A && git commit -m "Update workflows" && git push
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
docker exec n8n sh -c 'rm -rf /tmp/wfexp && mkdir -p /tmp/wfexp && n8n export:workflow --all --separate --output=/tmp/wfexp/ >/dev/null 2>&1'
docker cp n8n:/tmp/wfexp/. "$TMP/" && docker exec n8n rm -rf /tmp/wfexp
python3 "$REPO/scripts/sanitize.py" "$TMP" "$REPO/workflows"
git -C "$REPO" status --short
