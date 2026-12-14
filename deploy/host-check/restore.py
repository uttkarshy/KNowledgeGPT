"""One tiny quiescent synthetic fixture on an ephemeral runner. Never run on real data."""
import hashlib
import os
from pathlib import Path
import secrets
import subprocess
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

assert __debug__ and os.getenv("GITHUB_ACTIONS") == "true"
assert os.getenv("COMPOSE_PROJECT_NAME") == "kg-audit"
assert sys.platform == "linux"
base = ["docker", "compose"]


def pg(*args, data=None):
    return subprocess.check_output(base + ["exec", "-T", "postgres", *args], input=data)


def sql(db):
    return pg("psql", "-U", "knowledgegpt", "-d", db, "-At", "-v", "ON_ERROR_STOP=1", "-c",
              "SELECT temp_storage_key FROM documents ORDER BY id")


def transfer(bucket, key, data=None):
    code = """
import sys
from app.core.aws import get_s3_client
from app.core.config import get_settings
s3 = get_s3_client(get_settings())
args = dict(Bucket=sys.argv[1], Key=sys.argv[2])
if sys.argv[3] == "upload":
    s3.put_object(**args, Body=sys.stdin.buffer.read())
else:
    sys.stdout.buffer.write(s3.get_object(**args)["Body"].read())
"""
    return subprocess.check_output(base + ["exec", "-T", "backend", "python", "-c", code,
                                           bucket, key, "upload" if data else "read"], input=data)


source = sql("knowledgegpt")
key = source.decode().strip()
assert key.startswith("uploads/") and len(key.splitlines()) == 1 and "'" not in key
blob = transfer("kg-stage-fixture", key)
assert blob.startswith(b"%PDF")
dump = pg("pg_dump", "-U", "knowledgegpt", "-Fc", "knowledgegpt")
aes = AESGCM(AESGCM.generate_key(bit_length=256))


def roundtrip(name, payload):
    nonce = secrets.token_bytes(12)
    target = Path(os.environ["RUNNER_TEMP"]) / (name + ".enc")
    with target.open("xb") as f:
        f.write(nonce + aes.encrypt(nonce, payload, name.encode()))
    raw = target.read_bytes()
    return aes.decrypt(raw[:12], raw[12:], name.encode())


pg("createdb", "-U", "knowledgegpt", "restored")
pg("pg_restore", "-U", "knowledgegpt", "--exit-on-error", "-d", "restored", data=roundtrip("db", dump))
assert sql("restored") == source
transfer("kg-restore-fixture", key, data=roundtrip("object", blob))
restored = transfer("kg-restore-fixture", key)
assert hashlib.sha256(restored).digest() == hashlib.sha256(blob).digest()
print("PASS AES-256-GCM encrypted files restored to fresh DB and bucket, matching reference and SHA-256",
      "dump bytes", len(dump), "object bytes", len(blob))
