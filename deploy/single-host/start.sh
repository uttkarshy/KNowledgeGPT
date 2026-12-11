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
compose() { docker compose --env-file "$file" -p "$project" -f compose.single-host.yml "$@"; }
compose config --quiet
existing=$(docker volume ls --format '{{.Name}}')
for suffix in postgres_data redis_data minio_data clamav_data caddy_data caddy_config; do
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
compose build backend frontend minio s3-init
compose up -d --no-build --wait --wait-timeout 1200
