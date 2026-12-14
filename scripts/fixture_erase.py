"""Delete only this run's generated users and PDF in the isolated Compose fixture."""
import asyncio
import os
import re
import uuid
import time
from urllib.parse import urlparse

import httpx
from botocore.exceptions import ClientError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.aws import get_s3_client
from app.core.config import get_settings


async def inspect_rows(ids, seed_admin):
    engine = create_async_engine(get_settings().DATABASE_URL)
    params = {k: uuid.UUID(v) for k, v in ids.items()}
    try:
        async with engine.begin() as db:
            users = (await db.execute(text("SELECT id, email, role FROM users FOR UPDATE"))).all()
            expected = {params["user_b"]}
            if seed_admin:
                expected.add(params["user_a"])
            assert {u.id for u in users} == expected
            assert all(re.fullmatch(r"golden-[a-f0-9]{16}@example\.com", u.email) for u in users)
            if seed_admin:
                assert all(u.role == "user" for u in users)
                # Only after testing denial as an ordinary second account.
                await db.execute(text("UPDATE users SET role='admin' WHERE id=:user_b"), params)
            else:
                for table in ("documents", "document_chunks", "chat_citations"):
                    assert await db.scalar(text(f"SELECT count(*) FROM {table}")) == 0
                for table in ("api_usage_logs", "refresh_tokens", "credit_purchases"):
                    assert await db.scalar(text(f"SELECT count(*) FROM {table} WHERE user_id=:user_a"), params) == 0
                for table in ("knowledge_bases", "chat_sessions"):
                    assert await db.scalar(text(f"SELECT count(*) FROM {table} WHERE owner_id=:user_a"), params) == 0
                assert await db.scalar(text("SELECT count(*) FROM chat_messages WHERE session_id=:session_a"), params) == 0
    finally:
        await engine.dispose()


def wait_until_gone(a, path, expected):
    # FastAPI finalizes the session after sending HTTP 204. Bound visibility to two seconds.
    started = time.monotonic()
    attempts = 0
    while True:
        attempts += 1
        result = a.client.get(path, headers={"Authorization": "Bearer " + a.tokens["a"]})
        if result.status_code == expected:
            print("PASS post-delete status", expected, "checks", attempts, flush=True)
            return
        if result.status_code != 200 or time.monotonic() - started >= 2:
            print("FAIL fixture expected", expected, "saw", result.status_code, flush=True)
            raise AssertionError()
        time.sleep(0.1)


def erase(a, key):
    s = get_settings()
    assert __debug__ and os.environ.get("KG_SYNTHETIC") == "true"
    assert s.S3_BUCKET_NAME == "kg-stage-fixture" and s.AWS_S3_ENDPOINT_URL == "http://minio:9000"
    assert s.FRONTEND_BASE_URL == "https://stage.example.org" and s.SMTP_HOST == "mail"
    assert urlparse(s.DATABASE_URL).hostname == "postgres" and key.startswith("uploads/")
    # Private API only, the public proxy must never expose admin endpoints.
    a.client.close()
    a.client = httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=25)
    document = "/api/documents/" + a.ids["document"]
    account = "/api/admin/users/" + a.ids["user_a"]
    a.request("DELETE", document, account="b", expected=404)
    a.request("DELETE", account, account="b", expected=403)
    print("PASS foreign document and non-admin user deletion denied", flush=True)
    asyncio.run(inspect_rows(a.ids, True))
    a.request("DELETE", document, account="a", expected=204)
    wait_until_gone(a, document + "/status", 404)
    try:
        get_s3_client(s).head_object(Bucket=s.S3_BUCKET_NAME, Key=key)
    except ClientError as exc:
        assert exc.response["ResponseMetadata"]["HTTPStatusCode"] == 404
    else:
        raise AssertionError("fixture object remains")
    print("PASS owner deletion and missing private object", flush=True)
    a.request("DELETE", account, account="b", expected=204)
    # The first request after the 204 must reject the existing access token.
    a.request("GET", "/api/auth/me", account="a", expected=401)
    print("PASS post-delete status 401 checks 1", flush=True)
    assert a.request("GET", "/api/auth/me", account="b")["id"] == a.ids["user_b"]
    asyncio.run(inspect_rows(a.ids, False))
    print("PASS admin account deletion, cascades, session invalidation and surviving second user", flush=True)
