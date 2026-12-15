"""The only container process trusted with the AI Studio key. Python stdlib only."""
import http.client
import http.server
import json
import os
from pathlib import Path
import re
import socket
import ssl
import sys
import time

CHAT = "models/gemini-3.1-flash-lite"
EMBED = "models/gemini-embedding-001"
ROUTES = {
    ("GET", "/v1/" + CHAT): "models",
    ("GET", "/v1/" + EMBED): "models",
    ("POST", "/v1/" + EMBED + ":batchEmbedContents"): "embed",
    ("POST", "/v1/" + CHAT + ":streamGenerateContent?alt=sse"): "stream",
}
LIMIT = {"models": 2, "embed": 8, "stream": 2}
SOCK = "/dev/shm/inject"
REPORT = Path("/dev/shm/counts")
EVENTS = Path("/run/kg-memory.events")
MAX_RESPONSE = 512 * 1024


def require(value):
    if not value:
        raise ValueError()


def text_part(item):
    require(set(item) <= {"parts", "role"} and item.get("role", "user") in ("user", "model"))
    parts = item["parts"]
    require(len(parts) == 1 and set(parts[0]) == {"text"})
    value = parts[0]["text"]
    require(isinstance(value, str) and value.strip())
    return value


def validate(kind, raw):
    if kind == "models":
        require(raw == b"")
        return 0
    require(0 < len(raw) <= 32768)
    data = json.loads(raw)
    if kind == "embed":
        require(set(data) == {"requests"} and 1 <= len(data["requests"]) <= 4)
        for item in data["requests"]:
            require(set(item) == {"model", "outputDimensionality", "taskType", "content"})
            require(item["model"] == EMBED and item["outputDimensionality"] == 1536)
            require(item["taskType"] in ("RETRIEVAL_QUERY", "RETRIEVAL_DOCUMENT"))
            require(len(text_part(item["content"]).encode()) <= 1800)
        return len(data["requests"])
    require(kind == "stream" and set(data) == {"contents", "systemInstruction", "generationConfig"})
    cfg = data["generationConfig"]
    require(set(cfg) == {"temperature", "maxOutputTokens"} and 1 <= cfg["maxOutputTokens"] <= 768)
    require(1 <= len(data["contents"]) <= 4)
    require(text_part(data["systemInstruction"]).startswith("You are KnowledgeGPT"))
    for part in data["contents"]:
        text_part(part)
    require(text_part(data["contents"][-1]).startswith("Sources:"))
    return 0


def upstream(key, method, path, raw):
    # Never reuse inbound headers, follow redirects, accept a caller-supplied host or retry.
    conn = http.client.HTTPSConnection("generativelanguage.googleapis.com",
                                       timeout=35, context=ssl.create_default_context())
    try:
        conn.request(method, path, body=raw or None, headers={
            "x-goog-api-key": key, "Content-Type": "application/json", "Accept-Encoding": "identity"})
        resp = conn.getresponse()
        if resp.status != 200:
            return resp.status, b""
        return resp.status, resp.read(MAX_RESPONSE + 1)
    finally:
        conn.close()


def memory_check():
    # A read-only view of the entire stack, including events in sibling containers.
    data = EVENTS.read_text()
    events = dict(line.split() for line in data.splitlines())
    require(all(events[key] == "0" for key in ("oom", "oom_kill", "oom_group_kill")))


class Budget:
    def __init__(self, key, transport, report):
        self.key = key
        self.transport = transport
        self.report = report
        self.counts = dict.fromkeys(LIMIT, 0)
        self.items = 0
        self.last = 0
        self.failed = False
        self.seen = set()
        self.started = time.monotonic()
        self.save()

    def save(self):
        temp = self.report.with_suffix(".tmp")
        temp.write_text(json.dumps([*self.counts.values(), self.items, self.last, int(self.failed)]))
        temp.replace(self.report)

    def request(self, method, path, raw):
        try:
            kind = ROUTES[method, path]
            require(not self.failed and time.monotonic() - self.started < 600)
            require(self.counts[kind] < LIMIT[kind])
            require(kind == "models" or len(self.seen) == 2)
            require(kind != "models" or path not in self.seen)
            n = validate(kind, raw)
            require(self.items + n <= 12)
            memory_check()
            self.items += n
            self.counts[kind] += 1
            self.last = 0
            self.save()  # Charge one attempt before network I/O, even on timeout.
            status, body = self.transport(self.key, method, path, raw)
            self.last = status
            require(status == 200 and 0 < len(body) <= MAX_RESPONSE and self.key not in body)
            if kind == "models":
                model = json.loads(body)
                require(model["name"] == path[4:])
                needed = "embedContent" if path.endswith(EMBED) else "generateContent"
                require(needed in model["supportedGenerationMethods"])
                self.seen.add(path)
            return body, kind
        except Exception:
            self.failed = True  # Latch closed, including on quotas, malformed requests and redirects.
            raise
        finally:
            self.save()


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        try:
            self.connection.settimeout(10)
            length = int(self.headers.get("Content-Length", "0"))
            require(0 <= length <= 32768 and "Transfer-Encoding" not in self.headers)
            raw = self.rfile.read(length)
            require(len(raw) == length)
            body, kind = self.server.budget.request(self.command, self.path, raw)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream" if kind == "stream" else "application/json")
        except Exception:
            self.server.budget.failed = True
            self.server.budget.save()
            body = b'{"error":{"code":400,"message":"Acceptance gate closed"}}'
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST


class SilentServer(http.server.HTTPServer):
    def handle_error(self, *_):
        pass


def validate_key(key):
    # Auth keys can contain dots. Reject control, whitespace and header delimiter bytes.
    require(re.fullmatch(rb"[A-Za-z0-9._~+/=-]{24,1024}", key))


def serve(transport):
    os.umask(0o077)
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(SOCK)
        listener.listen(1)
        listener.settimeout(720)
        channel, _ = listener.accept()
        with channel, SilentServer(("0.0.0.0", 8080), Handler) as server:
            channel.settimeout(10)
            key = channel.makefile("rb").read(1025)
            memory_check()
            validate_key(key)
            server.budget = Budget(key, transport, REPORT)
            channel.sendall(b"ok")
            server.serve_forever()


def inject():
    # The key is never an argument, a file, or a Docker environment variable.
    memory_check()
    with socket.socket(socket.AF_UNIX) as channel:
        channel.settimeout(10)
        channel.connect(SOCK)
        channel.sendall(sys.stdin.buffer.read(1025))
        channel.shutdown(socket.SHUT_WR)
        require(channel.recv(2) == b"ok")


def stats():
    values = json.loads(REPORT.read_text())
    require(len(values) == 6 and all(type(x) is int and 0 <= x <= 599 for x in values))
    m, e, s, n, status, failed = values
    print(f"COUNTS models={m} embed={e} stream={s} texts={n} total={m+e+s} last_http={status} failed={failed}")
    require(not failed and m == 2 and e >= 3 and s == 2 and status == 200)


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["inject"]:
            inject()
        elif sys.argv[1:] == ["stats"]:
            stats()
        elif sys.argv[1:] == ["serve"]:
            serve(upstream)
        else:
            raise ValueError()
    except Exception:
        sys.exit(1)
