"""Never accept deployment configuration or output credentials."""
import os
import secrets

assert os.getenv("GITHUB_ACTIONS") == "true"
assert os.getenv("COMPOSE_PROJECT_NAME") == "kg-audit"
os.umask(0o077)
with open(".env", "x") as f:
    f.write("""SITE_HOST=stage.example.org
S3_BUCKET_NAME=kg-stage-fixture
MINIO_ROOT_USER=kg-audit-admin
STORAGE_USER=kg-audit-app
SMTP_HOST=mail
SMTP_PORT=1025
EMAIL_FROM=sender@example.org
SUPPORT_INBOX=support@example.org
REGISTRATION_ENABLED=true
LLM_CHAT_MODEL=unused-validation-only
RELEASE_ID=fixture
""")
    for name in ("DB_PASSWORD", "JWT_SECRET_KEY", "MINIO_ROOT_PASSWORD", "STORAGE_PASSWORD",
                 "SMTP_USER", "SMTP_PASSWORD", "GOOGLE_GEMINI_API_KEY"):
        print(f"{name}={secrets.token_hex(32)}", file=f)
