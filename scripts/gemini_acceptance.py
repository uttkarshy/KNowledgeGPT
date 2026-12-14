"""Exercise the existing smoke test through the bounded relay. Print only fixed evidence."""
import asyncio
import contextlib
import io
import logging
import math
import os
import ssl
import sys
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

import httpx

from smoke_test import Acceptance, QUESTION
from app.core.config import get_settings
from app.schemas.llm import EmbeddingRequest
from app.services.llm.factory import build_llm_provider
from app.services.llm.gemini_provider import GeminiProvider
from fixture_erase import erase


class Check(Acceptance):
    def request(self, method, path, **kwargs):
        data = super().request(method, path, **kwargs)
        if path == "/api/documents/upload-url":
            self.key = data["s3_key"]
            assert data["upload_url"].startswith("https://stage.example.org/kg-stage-fixture/uploads/")
        if path == "/api/documents/confirm" and kwargs.get("account") == "a":
            self.start = time.monotonic()
        if path.endswith("/status") and kwargs.get("account") == "a" and data.get("status") == "completed":
            self.seconds = time.monotonic() - self.start
        return data


async def probe(s):
    provider = build_llm_provider(s)
    assert type(provider) is GeminiProvider
    try:
        assert await provider.health_check()
        print("PASS model metadata for both pinned models", flush=True)
        result = await provider.embed(EmbeddingRequest(texts=[QUESTION], task_type="RETRIEVAL_QUERY"))
        assert result.model == "gemini-embedding-001" and result.dimensions == 1536
        assert len(result.embeddings) == 1 and abs(math.hypot(*result.embeddings[0]) - 1) < 0.001
        print("PASS normalized 1536-dimensional query vector", flush=True)
    finally:
        await provider.aclose()


def main(kind):
    assert __debug__ and kind in ("text", "scan") and os.getenv("KG_SYNTHETIC") == "true"
    s = get_settings()
    assert s.SMTP_HOST == "mail" and s.VIRUS_SCAN_ENABLED and s.S3_BUCKET_NAME == "kg-stage-fixture"
    assert s.FRONTEND_BASE_URL == "https://stage.example.org" and s.GOOGLE_GEMINI_BASE_URL == "http://gate:8080"
    assert s.LLM_CHAT_MODEL == "gemini-3.1-flash-lite" and s.LLM_EMBEDDING_MODEL == "gemini-embedding-001"
    assert s.LLM_MAX_RETRIES == s.CELERY_TASK_MAX_RETRIES == 0 and s.LLM_EMBEDDING_DIMENSIONS == 1536
    assert not s.OPENAI_API_KEY and not s.LLM_FALLBACK_PROVIDER
    asyncio.run(probe(s))
    test = Check(SimpleNamespace(base_url="http://127.0.0.1:8000", scan_only=kind == "scan",
                                 processing_timeout=240, pdf_output=None, services_only=False,
                                 verify_database=True, s3_transport_url=None))
    # Polling cadence coincides with Gunicorn's idle keep-alive timeout. No POST retries.
    test.client.close()
    test.client = httpx.Client(base_url=test.args.base_url, trust_env=False, timeout=30,
                               limits=httpx.Limits(max_keepalive_connections=0))
    test.upload_tls = ssl.create_default_context(cafile="/tmp/ca.crt")
    # Do not emit smoke_test's own provider labels, IDs, document details or exception text.
    with contextlib.redirect_stdout(io.StringIO()):
        test.run()
    print(f"PASS {kind} PDF indexing through Celery including polling seconds={test.seconds:.2f}")
    print("PASS both answer facts, pages 1 and 2, stored excerpts, chunk IDs, out-of-scope rejection")
    print("PASS cross-user HTTP, chat, vector isolation and persisted normalized embeddings", flush=True)
    assert input("RESTORE_READY\n") == "restored"
    erase(test, test.key)


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    try:
        main(sys.argv[1])
    except Exception as exc:
        print("FAIL check", type(exc).__name__)
        for item in traceback.extract_tb(exc.__traceback__):
            name = Path(item.filename).name
            if name in ("smoke_test.py", "gemini_acceptance.py", "fixture_erase.py"):
                print("FAIL location", name, item.lineno)
        sys.exit(1)
