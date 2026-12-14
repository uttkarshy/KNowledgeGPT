#!/bin/bash
set -eu
if test -s "$RUNNER_TEMP/monitor"; then
  kill -TERM "$(cat "$RUNNER_TEMP/monitor")" || true
  sleep 2
  cat "$RUNNER_TEMP/samples"
fi
df -BM /
docker system df
docker ps -a --filter label=com.docker.compose.project=kg-audit --format '{{.Names}} {{.Status}}'
cd /sys/fs/cgroup/kgaudit.slice
echo "METRIC limit_bytes=$(cat memory.max) peak_bytes=$(cat memory.peak) swap_max=$(cat memory.swap.max)"
cat memory.events
test "$(cat memory.swap.max)" = 0
test "$(cat memory.max)" = "$(( ${RAM%G} * 1024 * 1024 * 1024 ))"
grep -q '^oom_kill 0$' memory.events
grep -q '^METRIC sampled' "$RUNNER_TEMP/samples"
