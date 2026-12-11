"""Check the actual Caddy route order with synthetic upstreams and a loopback listener."""
import argparse
import http.client
import os
import socket
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Recorder(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.requests.append((self.command, self.path, self.headers.get("Host")))
        self.send_response(204)
        self.end_headers()

    do_PUT = do_GET

    def log_message(self, *_):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("caddy", help="Caddy binary matching the deployment image version")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), Recorder) as service, tempfile.TemporaryDirectory() as tmp:
        service.requests = []
        threading.Thread(target=service.serve_forever, daemon=True).start()
        upstream = f"127.0.0.1:{service.server_port}"
        config = (ROOT / "deploy/single-host/Caddyfile").read_text()
        for target in ("backend:8000", "frontend:3000", "minio:9000"):
            config = config.replace(target, upstream)
        path = Path(tmp, "Caddyfile")
        path.write_text("{\n admin off\n}\n" + config)
        with socket.socket() as available:
            available.bind(("127.0.0.1", 0))
            port = available.getsockname()[1]
        origin = f"127.0.0.1:{port}"
        env = {**os.environ, "SITE_HOST": "http://" + origin, "S3_BUCKET_NAME": "kg-stage-fixture",
               "XDG_CONFIG_HOME": tmp, "XDG_DATA_HOME": tmp}
        proxy = subprocess.Popen([args.caddy, "run", "--config", str(path)], env=env,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if proxy.poll() is not None:
                    raise RuntimeError("Caddy failed to start")
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                        break
                except OSError:
                    time.sleep(0.05)
            def status(method, url):
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                try:
                    conn.request(method, url)
                    return conn.getresponse().status
                finally:
                    conn.close()
            for private in ("/api/admin", "/api/admin/users", "/admin", "/admin/", "/health/deep", "/openapi.json"):
                assert status("GET", private) == 404, private
            assert not service.requests
            assert status("GET", "/health") == 204
            assert status("GET", "/privacy") == 204
            upload = "/kg-stage-fixture/uploads/synthetic/a%20b.pdf?example=a%2Fb&order=2"
            assert status("PUT", upload) == 204
            assert service.requests[-1] == ("PUT", upload, origin)
            print("PASS: Caddy private routes, public routes, and unchanged upload path/query/Host")
        finally:
            proxy.terminate()
            proxy.wait(timeout=10)
            service.shutdown()


if __name__ == "__main__":
    main()
