"""A separate synthetic probe. No generation, embedding or external email calls."""
import asyncio
import os
import re
import ssl
import time
import traceback
import uuid
from pathlib import Path
from types import SimpleNamespace

from botocore.exceptions import ClientError
import cv2
import fitz
import httpx
import onnxruntime
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from smoke_test import Acceptance, FILENAME, create_pdf
from app.core.aws import get_s3_client
from app.core.config import get_settings
from app.db.contract import check_embedding_contract
from app.models.document import Document
from app.services.document_service import delete_document
from app.services.extraction.pdf_extractor import PDFExtractor
from app.services.upload.virus_scan import scan_file


async def transaction(settings, ids):
    engine = create_async_engine(settings.DATABASE_URL)
    ident = uuid.UUID(ids["document"])
    async with AsyncSession(engine) as session:
        await check_embedding_contract(session, settings)
        doc = await session.get(Document, ident)
        assert doc.temp_storage_key.startswith("uploads/")
        # Test the DB path only. Never call storage deletion or commit a deletion.
        doc.temp_storage_key = None
        await session.flush()
        await delete_document(session, settings=settings, document_id=ident, owner_id=uuid.UUID(ids["user_a"]))
        await session.flush()
        assert await session.get(Document, ident) is None
        await session.rollback()
        assert (await session.get(Document, ident)).temp_storage_key
    await engine.dispose()
    print("PASS pgvector vector(1536) contract, synthetic row deletion and rollback")


def main():
    settings = get_settings()
    base = "https://stage.example.org"
    assert __debug__ and os.environ.get("KG_SYNTHETIC") == "true"
    assert settings.FRONTEND_BASE_URL == base and settings.S3_BUCKET_NAME == "kg-stage-fixture"
    assert settings.VIRUS_SCAN_ENABLED and settings.SMTP_HOST == "mail"
    print("Native OpenCV and ONNX Runtime", cv2.__version__, onnxruntime.__version__)
    tls = ssl.create_default_context(cafile="/tmp/ca.crt")
    a = Acceptance(SimpleNamespace(base_url=base))
    a.client.close()
    a.client = httpx.Client(base_url=base, verify=tls, timeout=40, trust_env=False)
    for path in ("/health", "/login", "/privacy", "/delete-account"):
        assert a.client.get(path).status_code == 200, path
        print("HTTPS", path, 200)
    assert a.client.get("/login").status_code == 200
    assert a.client.get("/api/admin").status_code == 404
    a.account("a")
    a.account("b")
    print("PASS two user signups and logins through private TLS proxy")
    data = create_pdf(True)
    with fitz.open(stream=data, filetype="pdf") as pdf:
        assert len(pdf) == 2 and not any(page.get_text().strip() for page in pdf)
    assert len(data) < settings.MAX_UPLOAD_SIZE_BYTES
    result = a.request("POST", "/api/documents/upload-url", account="a", expected=201, json={
        "knowledge_base_id": a.ids["kb_a"], "filename": FILENAME,
        "content_type": "application/pdf", "size_bytes": len(data)})
    a.ids["document"] = result["document_id"]
    url = result["upload_url"]
    assert url.startswith(base + "/kg-stage-fixture/uploads/")
    try:
        response = a.client.put(url, headers={"Content-Type": "application/pdf"}, content=data)
    except httpx.HTTPError as exc:
        raise RuntimeError(type(exc).__name__) from None
    assert response.status_code in (200, 204), response.status_code
    saved = get_s3_client(settings).get_object(Bucket=settings.S3_BUCKET_NAME, Key=result["s3_key"])["Body"].read()
    assert saved == data
    assert httpx.get(f"http://minio:9000/{settings.S3_BUCKET_NAME}/{result['s3_key']}",
                     trust_env=False).status_code == 403
    s3 = get_s3_client(settings)
    for check in (lambda: s3.list_objects_v2(Bucket=settings.S3_BUCKET_NAME),
                  lambda: s3.get_object(Bucket=settings.S3_BUCKET_NAME, Key="outside/fixture")):
        try:
            check()
        except ClientError as exc:
            assert exc.response["ResponseMetadata"]["HTTPStatusCode"] == 403, exc.response["Error"]["Code"]
        else:
            raise AssertionError("excess storage privileges")
    print("PASS anonymous read, application bucket listing and outside-prefix read denied")
    estimate = a.request("POST", f"/api/documents/{a.ids['document']}/estimate", account="a")
    assert estimate["estimated_credits"] is not None
    print("PASS unmodified signed HTTPS PUT via Caddy, exact private readback, PDF estimate")
    for path in (f"/api/knowledge-bases/{a.ids['kb_a']}", f"/api/documents/{a.ids['document']}/status",
                 f"/api/chat/sessions/{a.ids['session_a']}/messages"):
        a.request("GET", path, account="b", expected=404)
    a.request("POST", "/api/documents/confirm", account="b", expected=404, json={"document_id": a.ids["document"]})
    print("PASS foreign KB, document, chat and confirmation denied")
    asyncio.run(transaction(settings, a.ids))
    for scan in (False, True):
        path = Path("/tmp/fixture-%s.pdf" % scan)
        path.write_bytes(saved if scan else create_pdf(False))
        scan_file(file_path=str(path), settings=settings)
        start = time.perf_counter()
        doc = PDFExtractor().extract(str(path), settings=settings)
        elapsed = time.perf_counter() - start
        assert doc.page_count == 2 and all(p.was_ocr == scan for p in doc.pages)
        words = " ".join(b.text.lower() for p in doc.pages for b in p.blocks)
        assert "archive" in words and "37" in words
        print(f"PASS ClamAV and two-page extract OCR={scan} seconds={elapsed:.3f}")
    with httpx.Client(base_url="http://mail:8025/api/v1/", trust_env=False) as mailbox:
        messages = mailbox.get("messages").json()["messages"]
        assert len(messages) == 2
        verified = set()
        for msg in messages:
            body = mailbox.get("message/" + msg["ID"]).json()["HTML"]
            token = re.search(r'verify-email\?token=([^"<>]+)', body).group(1)
            user = a.request("POST", "/api/auth/verify-email", json={"token": token})
            assert user["is_verified"]
            verified.add(user["id"])
        assert verified == {a.ids["user_a"], a.ids["user_b"]}
        print("PASS local Mailpit SMTP and both verification links, no external delivery")


    from fixture_erase import erase
    assert input("RESTORE_READY\n") == "restored"
    erase(a, result["s3_key"])


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAIL fixture", type(exc).__name__)
        for frame in traceback.extract_tb(exc.__traceback__):
            name = Path(frame.filename).name
            if name in ("host_probe.py", "fixture_erase.py", "smoke_test.py"):
                print("FAIL fixture location", name, frame.lineno)
        raise SystemExit(1) from None
