"""Observe the actual HTTP response boundary, before request dependency cleanup."""
import os
import uuid

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api import admin, auth
from app.core.config import get_settings
from app.db import session
from app.models import AuditLog, RefreshToken, User
from app.models.enums import AuditAction, UserRole
from app.services.auth.service import issue_token_pair

pytestmark = pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="Requires migrated test PostgreSQL")


class RejectDeleteCommit(AsyncSession):
    """Simulate a failed commit after the SQL has been sent but before it is durable."""

    async def commit(self):
        deleting = any(isinstance(row, User) for row in self.deleted)
        if deleting:
            await self.flush()
            raise RuntimeError("Synthetic database commit failure")
        await super().commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("fail_commit", [False, True], ids=["committed", "rolled-back"])
async def test_deleted_account_access_at_first_response(monkeypatch, fail_commit):
    settings = get_settings()
    assert settings.ENVIRONMENT in {"test", "testing", "development"}
    engine = create_async_engine(settings.DATABASE_URL)
    factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    # Keep the real get_db dependency and token validation. Use a fresh engine in this loop.
    monkeypatch.setattr(session, "AsyncSessionLocal", async_sessionmaker(
        engine, class_=RejectDeleteCommit if fail_commit else AsyncSession,
        expire_on_commit=False, autoflush=False,
    ))
    app = FastAPI()
    app.include_router(admin.router)
    app.include_router(auth.router)
    try:
        async with factory.begin() as db:
            operator = User(email=f"operator-{uuid.uuid4().hex}@example.com", role=UserRole.ADMIN)
            target = User(email=f"target-{uuid.uuid4().hex}@example.com")
            db.add_all([operator, target])
            await db.flush()
            pairs = [
                await issue_token_pair(db, user=user, settings=settings, user_agent=None, ip_address=None)
                for user in (operator, target)
            ]
            target_id = target.id
        operator_auth, user_auth = [{"Authorization": "Bearer " + pair.access_token} for pair in pairs]
        observations = []
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as probe:
            async def observe(scope, receive, send):
                async def emit(message):
                    await send(message)
                    if message["type"] == "http.response.start":
                        # A separate connection observes exactly what a new request can see.
                        # Waiting for ASGITransport.delete() to return would mask a late commit.
                        response = await probe.get("/api/auth/me", headers=user_auth)
                        observations.append((message["status"], response.status_code))

                await app(scope, receive, emit)

            assert (await probe.get("/api/auth/me", headers=user_auth)).status_code == 200
            transport = httpx.ASGITransport(app=observe, raise_app_exceptions=not fail_commit)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                result = await client.delete(f"/api/admin/users/{target_id}", headers=operator_auth)

            expected = (500, 200) if fail_commit else (204, 401)
            assert observations == [expected]
            assert result.status_code == expected[0]
            assert (await probe.get("/api/auth/me", headers=user_auth)).status_code == expected[1]
            assert (await probe.get("/api/auth/me", headers=operator_auth)).status_code == 200
            async with factory() as verify:
                assert (await verify.get(User, target_id) is not None) == fail_commit
                refresh_count = await verify.scalar(
                    select(func.count()).select_from(RefreshToken).where(RefreshToken.user_id == target_id)
                )
                assert refresh_count == int(fail_commit)
                audit_count = await verify.scalar(select(func.count()).select_from(AuditLog).where(
                    AuditLog.action == AuditAction.DELETE_USER, AuditLog.resource_id == str(target_id)
                ))
                assert audit_count == int(not fail_commit)
            if not fail_commit:
                refresh = await probe.post("/api/auth/refresh", json={"refresh_token": pairs[1].refresh_token})
                assert refresh.status_code == 401
    finally:
        await engine.dispose()
