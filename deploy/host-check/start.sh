#!/bin/bash
set -euo pipefail
python3 -u deploy/host-check/measure.py >"$RUNNER_TEMP/samples" 2>/dev/null </dev/null &
echo "$!" >"$RUNNER_TEMP/monitor"
docker compose up -d --quiet-pull --no-build --wait --wait-timeout 540 >/dev/null 2>&1 || { echo 'Boot failed'; exit 1; }
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt "$RUNNER_TEMP/root.crt"
chmod 644 "$RUNNER_TEMP/root.crt"
docker compose cp "$RUNNER_TEMP/root.crt" backend:/tmp/ca.crt
