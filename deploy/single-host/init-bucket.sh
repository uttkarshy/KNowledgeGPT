#!/bin/sh
set -eu
mc alias set host http://minio:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null
mc mb --ignore-existing "host/$S3_BUCKET_NAME"
# Each application key can only access temporary upload objects in this bucket.
cat > /tmp/kg-policy.json <<JSON
{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":["s3:GetObject","s3:PutObject","s3:DeleteObject"],"Resource":["arn:aws:s3:::$S3_BUCKET_NAME/uploads/*"]}]}
JSON
mc admin policy create host kg-upload /tmp/kg-policy.json >/dev/null
mc admin user add host "$STORAGE_USER" "$STORAGE_PASSWORD" >/dev/null
mc admin policy attach host kg-upload --user "$STORAGE_USER" >/dev/null
