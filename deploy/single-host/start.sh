#!/bin/sh
set -eu
# Run from any directory, with an absolute path to the private environment file.
mode=${1:-}
project=${2:-}
file=${3:-}
case "$mode" in fresh|resume) ;; *) echo "Usage: start.sh fresh|resume kg-stage|kg-live /absolute/private.env" >&2; exit 2;; esac
case "$project" in kg-stage|kg-live) ;; *) echo "Select kg-stage or kg-live." >&2; exit 2;; esac
case "$file" in /*) ;; *) echo "Use an absolute environment file path." >&2; exit 2;; esac
test -r "$file"
cd "$(dirname "$0")/../.."
arch=$(docker version --format '{{.Server.Arch}}')
store=${KG_STORE:-minio}
case "$store" in
    minio) volume=minio_data; other=objects_data;;
    seaweedfs) volume=objects_data; other=minio_data;;
    *) echo "Select minio or seaweedfs" >&2; exit 2;;
esac
case "$arch" in
    amd64|arm64) ;;
    *) echo "Unsupported server architecture" >&2; exit 2;;
esac
compose() {
    if [ "$arch" = arm64 ]; then set -- -f compose.arm64.yml "$@"; fi
    if [ "$store" = seaweedfs ]; then set -- -f compose.private-s3.yml "$@"; fi
    docker compose --env-file "$file" -p "$project" -f compose.single-host.yml "$@"
}
compose config --quiet
existing=$(docker volume ls --format '{{.Name}}')
if echo "$existing" | grep -Fxq "${project}_$other"; then
    echo "Project already uses another object store. Select its original driver." >&2
    exit 1
fi
for suffix in postgres_data redis_data "$volume" clamav_data caddy_data caddy_config; do
    present=no
    if echo "$existing" | grep -Fxq "${project}_$suffix"; then present=yes; fi
    if [ "$mode" = fresh ] && [ "$present" = yes ]; then
        echo "A target volume already exists. Inspect the project before resuming." >&2
        exit 1
    fi
    if [ "$mode" = resume ] && [ "$present" = no ]; then
        echo "A project volume is missing. Inspect the backup or partial initialization before proceeding." >&2
        exit 1
    fi
done
export COMPOSE_PARALLEL_LIMIT=1
case "${KG_IMAGES:-build}" in
    build)
        set -- backend frontend
        if [ "$store" = minio ]; then set -- "$@" minio s3-init; fi
        if [ "$arch" = arm64 ]; then set -- "$@" clamav; fi
        compose build "$@"
        compose up -d --no-build --wait --wait-timeout 1200
        ;;
    preloaded)
        compose up -d --no-build --pull never --wait --wait-timeout 1200
        ;;
    *) echo "Select build or preloaded" >&2; exit 2;;
esac
compose exec -T backend python /opt/knowledgegpt-scripts/verify_release.py
