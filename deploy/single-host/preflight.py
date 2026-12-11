"""Check host-only settings before initializing persistent volumes. Emit field names only."""
import os
import re
import sys
from urllib.parse import urlsplit

sys.path.insert(0, "/app")
from app.core.config import get_settings

settings = get_settings()
env = os.environ
db_password = urlsplit(settings.DATABASE_URL).password or ""
private_values = (db_password, settings.JWT_SECRET_KEY, settings.AWS_SECRET_ACCESS_KEY, env["MINIO_ROOT_PASSWORD"])
if any(not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", value or "") for value in private_values):
    sys.exit("Generate separate URL-safe DB, JWT, storage and MinIO root secrets (32–128 characters).")
if len(set(private_values)) != len(private_values):
    sys.exit("DB, JWT, storage and root secrets must differ.")
if env["MINIO_ROOT_USER"] == env["AWS_ACCESS_KEY_ID"] or env["MINIO_ROOT_USER"].lower() == "minioadmin":
    sys.exit("Use distinct custom operator and application storage accounts.")
if not re.fullmatch(r"[a-z][a-z0-9-]{2,61}[a-z0-9]", settings.S3_BUCKET_NAME):
    sys.exit("Use a DNS-compatible bucket name.")
if settings.S3_BUCKET_NAME.lower().endswith(("-dev", "-test")):
    sys.exit("Use a dedicated staging or production bucket.")
