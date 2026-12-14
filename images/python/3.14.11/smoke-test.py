"""Smoke test: a tiny app under production constraints.

scripts/test runs it with --read-only, --tmpfs /tmp, --cap-drop ALL,
--security-opt no-new-privileges and uid 65532. It serves HTTP on an
unprivileged port, calls itself, and keeps state in SQLite under /tmp.
"""

import http.server
import json
import os
import sqlite3
import threading
import urllib.request

assert os.getuid() == 65532, "must run as nonroot"

db = sqlite3.connect("/tmp/smoke.db", check_same_thread=False)
db.execute("CREATE TABLE hits (path TEXT)")


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        db.execute("INSERT INTO hits VALUES (?)", (self.path,))
        body = json.dumps({"ok": True, "hits": db.execute("SELECT count(*) FROM hits").fetchone()[0]})
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 8080), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()

for _ in range(3):
    with urllib.request.urlopen("http://127.0.0.1:8080/health") as resp:
        data = json.load(resp)
server.shutdown()

assert data == {"ok": True, "hits": 3}, data
try:
    open("/app/should-fail", "w")
    raise SystemExit("root filesystem is writable")
except OSError:
    pass

print("smoke ok: http + sqlite on read-only rootfs as uid 65532")
