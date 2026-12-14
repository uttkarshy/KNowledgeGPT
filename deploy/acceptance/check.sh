#!/bin/bash
set -euo pipefail
case "$PDF" in text|scan) ;; *) exit 1;; esac
test -z "${KG_RELAY_INPUT:-}"
docker compose exec -T backend python -u /opt/knowledgegpt-scripts/gemini_acceptance.py "$PDF" 2>/dev/null
