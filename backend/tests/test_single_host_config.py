import secrets

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def overrides():
    return dict(
        ENVIRONMENT="staging",
        JWT_SECRET_KEY=secrets.token_hex(32),
        DATABASE_URL="postgresql+asyncpg://app:" + secrets.token_hex(24) + "@postgres/stage",
        REDIS_URL="redis://redis:6379/0",
        FRONTEND_BASE_URL="https://stage.example.org",
        CORS_ALLOWED_ORIGINS=["https://stage.example.org"],
        AWS_S3_ENDPOINT_URL="http://minio:9000",
        AWS_S3_PUBLIC_ENDPOINT_URL="https://stage.example.org",
        AWS_ACCESS_KEY_ID="stage-app",
        AWS_SECRET_ACCESS_KEY=secrets.token_hex(32),
        LLM_CHAT_MODEL="selected-by-operator",
    )


@pytest.mark.parametrize("key,value", [
    ("FRONTEND_BASE_URL", "https://localhost"),
    ("AWS_S3_PUBLIC_ENDPOINT_URL", "http://minio:9000"),
    ("CORS_ALLOWED_ORIGINS", ["https://127.0.0.1"]),
    ("DATABASE_URL", "postgresql+asyncpg://test:test@postgres/test"),
    ("AWS_SECRET_ACCESS_KEY", "knowledgegpt-local-only"),
    ("JWT_SECRET_KEY_PREVIOUS", "test-secret"),
    ("VIRUS_SCAN_ENABLED", False),
    ("LLM_CHAT_MODEL", ""),
])
def test_staging_rejects_local_defaults(key, value):
    cfg = overrides()
    Settings(**cfg)
    with pytest.raises(ValidationError):
        Settings(**{**cfg, key: value})
