#!/bin/bash
set -euo pipefail
test "$GITHUB_ACTIONS" = true
test "$COMPOSE_PROJECT_NAME" = kg-audit
test -z "${GOOGLE_GEMINI_API_KEY:-}"
case "$RAM" in 3G|6G) ;; *) exit 1;; esac
test "$(docker info --format '{{.CgroupDriver}}')" = systemd
python3 deploy/host-check/fixture.py
sed -i '1a\    tls internal' deploy/single-host/Caddyfile
sudo systemd-run --unit=kgkeeper --slice=kgaudit.slice sleep 3000
sudo systemctl set-property --runtime kgaudit.slice CPUQuota=200% MemoryMax="$RAM" MemorySwapMax=0
python3 deploy/host-check/limits.py
docker compose config --quiet
df -BM /
docker compose build --quiet backend frontend >/dev/null 2>&1 || { echo 'Build failed'; exit 1; }
df -BM /
