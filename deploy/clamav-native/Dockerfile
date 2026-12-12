# Only the platform-independent virus database is copied from the official image.
FROM --platform=linux/amd64 clamav/clamav:stable@sha256:cc5dfc094ba3afcec914ce00a860e9263d24ac6625131fc69c943cdd2bae5f56 AS definitions
FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    clamav-daemon clamdscan clamav-freshclam ca-certificates && rm -rf /var/lib/apt/lists/* && \
    printf '%s\n' 'Foreground yes' 'TCPSocket 3310' 'TCPAddr 0.0.0.0' 'DatabaseDirectory /var/lib/clamav' \
    'MaxThreads 2' 'MaxQueue 8' 'ConcurrentDatabaseReload no' 'SelfCheck 600' 'StreamMaxLength 10M' > /etc/clamav/clamd.conf && \
    printf '%s\n' 'DatabaseDirectory /var/lib/clamav' 'DatabaseMirror database.clamav.net' 'Checks 12' > /etc/clamav/freshclam.conf
COPY --from=definitions --chown=clamav:clamav /var/lib/clamav/ /var/lib/clamav/
USER clamav
CMD ["sh", "-ec", "freshclam -d && exec clamd --foreground=true"]
