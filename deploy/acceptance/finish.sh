#!/bin/bash
set -eu
# Only counters leave the relay. Stop it even when it rejected the input.
trap 'docker stop -t 2 kg-acceptance-gate >/dev/null 2>&1 || true' EXIT
docker exec kg-acceptance-gate python -I -S -B /gate.py stats
