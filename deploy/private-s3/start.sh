#!/bin/sh
set -eu
umask 077
case "$STORAGE_USER$STORAGE_PASSWORD$S3_BUCKET_NAME" in
    *[!a-zA-Z0-9_-]*) echo "Invalid storage identifiers" >&2; exit 1;;
esac
test -n "$STORAGE_USER" && test -n "$S3_BUCKET_NAME" && test "${#STORAGE_PASSWORD}" -ge 32
buckets=$S3_BUCKET_NAME
extra=''
if [ "${KG_RESTORE_FIXTURE:-}" = yes ]; then
    test "$S3_BUCKET_NAME" = kg-stage-fixture
    buckets=$buckets,kg-restore-fixture
    extra=',"Read:kg-restore-fixture/uploads/*","Write:kg-restore-fixture/uploads/*"'
fi
cat > /tmp/s3.json <<JSON
{"identities":[{"name":"uploader","credentials":[{"accessKey":"$STORAGE_USER","secretKey":"$STORAGE_PASSWORD"}],"actions":["Read:$S3_BUCKET_NAME/uploads/*","Write:$S3_BUCKET_NAME/uploads/*"$extra]}]}
JSON
unset STORAGE_USER STORAGE_PASSWORD
exec weed mini -dir=/data -ip=127.0.0.1 -ip.bind=127.0.0.1 -bucket="$buckets" \
    -s3.config=/tmp/s3.json -s3.iam=false -webdav=false -admin.ui=false -mq.broker=false \
    -s3.port.iceberg=0 -s3.port.lance=0 -master.volumeSizeLimitMB=128 -volume.max=40
