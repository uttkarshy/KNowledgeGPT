#!/bin/bash
set -euo pipefail
case "$PDF" in text|scan) ;; *) exit 1;; esac
test -z "${KG_RELAY_INPUT:-}"
/usr/bin/python3 -u deploy/host-check/offline.py indexed
