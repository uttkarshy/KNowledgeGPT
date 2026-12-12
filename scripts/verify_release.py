"""Read-only production checks run inside the backend. No secrets or URLs in errors."""
import argparse
import asyncio
import logging
import os
import socket
import sys
from datetime import datetime, timezone

sys.path.insert(0, "/app")


def check_signatures(reply, now):
    # clamd VERSION on our UTC Linux images. Reject unknown formats.
    stamp = datetime.strptime(reply.split("/", 2)[2].strip(), "%a %b %d %H:%M:%S %Y")
    age = (now - stamp.replace(tzinfo=timezone.utc)).total_seconds() / 3600
    if not 0 <= age <= 72:
        raise RuntimeError("Signature update required")
    return age


def scanner(host, port):
    with socket.create_connection((host, port), timeout=10) as sock:
        sock.sendall(b"zVERSION\\0")
        reply = sock.recv(1024)
    return check_signatures(reply.rstrip(b"\\0").decode(), datetime.now(timezone.utc))


async def check_models():
    from app.services.llm.factory import get_llm_provider
    provider = get_llm_provider()
    try:
        if not await asyncio.wait_for(provider.health_check(), timeout=30):
            raise RuntimeError("Model metadata unavailable")
    finally:
        await provider.aclose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", action="store_true", help="Also query approved Gemini model metadata")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    stage = "deployment configuration"
    try:
        from app.core.config import get_settings
        s = get_settings()
        if (s.ENVIRONMENT not in {"production", "staging"} or os.getenv("KG_SYNTHETIC")
                or not s.VIRUS_SCAN_ENABLED or s.LLM_PROVIDER.value != "gemini" or s.LLM_FALLBACK_PROVIDER
                or s.LLM_EMBEDDING_DIMENSIONS != 1536 or s.LLM_EMBEDDING_MODEL != "gemini-embedding-001"
                or s.LLM_CHAT_MODEL == "unused-validation-only" or not s.SMTP_USE_TLS
                or not s.SMTP_HOST or s.SMTP_HOST == "mail"):
            raise ValueError
        stage = "ClamAV connectivity and loaded signatures no older than 72 hours"
        age = scanner(s.CLAMAV_HOST, s.CLAMAV_PORT)
        print(f"PASS loaded ClamAV signature age {age:.1f} h")
        if args.models:
            stage = "Gemini model metadata"
            asyncio.run(check_models())
            print("PASS both models discoverable. Inference, cost and quota require separate checks.")
    except Exception as exc:
        sys.exit(f"NO-GO {stage} ({type(exc).__name__})")


if __name__ == "__main__":
    main()
