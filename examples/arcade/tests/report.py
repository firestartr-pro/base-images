"""Results page of the arcade's integration tests: runs test_arcade and serves what happened.

    GET  /               the checks (group, name, description, status, time, error), and the
                         runtime each service reports
    GET  /results.json   the same, for scripts
    POST /run            run the suite again (the page has a button)
    GET  /health         for the container healthcheck

The suite runs once at start (as soon as the site answers) and again on every POST /run.
Standard library only: http.server, unittest, threading. Port: REPORT_PORT (default 8091).
"""
import html
import json
import os
import threading
import time
import unittest
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import test_arcade

PORT = int(os.environ.get("REPORT_PORT", "8091"))
BASE = test_arcade.BASE

state = {"status": "waiting", "started": None, "finished": None, "summary": {}, "checks": [], "runtimes": {}}
lock = threading.Lock()
running = threading.Lock()


class Recorder(unittest.TestResult):
    """Collects every test as a check: its group, name, description, status, duration, detail."""

    def __init__(self):
        super().__init__()
        self.checks, self._t0 = [], 0.0

    def startTest(self, test):
        super().startTest(test)
        self._t0 = time.monotonic()

    def _record(self, test, status, detail=""):
        cls = type(test)
        name = test.id().rsplit(".", 1)[-1]
        self.checks.append({
            "group": cls.__name__,
            "group_description": (cls.__doc__ or "").strip().splitlines()[0] if cls.__doc__ else "",
            "name": name.removeprefix("test_").replace("_", " "),
            "description": test.shortDescription() or "",
            "status": status,
            "seconds": round(time.monotonic() - self._t0, 3),
            "detail": detail,
        })

    def addSuccess(self, test):
        super().addSuccess(test)
        self._record(test, "passed")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._record(test, "failed", self.failures[-1][1])

    def addError(self, test, err):
        super().addError(test, err)
        self._record(test, "error", self.errors[-1][1])

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._record(test, "skipped", reason)


def wait_for_site(seconds=120):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(BASE + "/api/health", timeout=3) as res:
                if res.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(2)
    return False


def runtimes():
    try:
        with urllib.request.urlopen(BASE + "/api/health", timeout=5) as res:
            services = json.load(res)["services"]
        return {name: s.get("runtime", "") for name, s in sorted(services.items())}
    except Exception as err:
        return {"error": str(err)}


def run_suite():
    if not running.acquire(blocking=False):
        return  # a run is already going
    try:
        with lock:
            state.update(status="running", started=now(), finished=None)
        if not wait_for_site():
            with lock:
                state.update(status="error", finished=now(), checks=[], summary={"error": f"{BASE} did not answer"})
            return
        result = Recorder()
        unittest.defaultTestLoader.loadTestsFromModule(test_arcade).run(result)
        counts = {s: sum(c["status"] == s for c in result.checks) for s in ("passed", "failed", "error", "skipped")}
        with lock:
            state.update(status="passed" if result.wasSuccessful() else "failed", finished=now(),
                         checks=result.checks, summary=counts, runtimes=runtimes())
    finally:
        running.release()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


STYLE = """
:root { color-scheme: light dark; --bg: #f6f6f8; --fg: #1c1c22; --dim: #6b6b78; --card: #fff; --line: #e3e3ea;
        --pass: #1a7f37; --fail: #cf222e; --skip: #7d6608; --run: #0969da; }
@media (prefers-color-scheme: dark) { :root { --bg: #0d0d14; --fg: #e8e8ee; --dim: #9a9aa8; --card: #16161f;
        --line: #2a2a38; --pass: #3fb950; --fail: #f85149; --skip: #d29922; --run: #58a6ff; } }
* { box-sizing: border-box; }
body { margin: 0; font: 15px/1.5 system-ui, sans-serif; background: var(--bg); color: var(--fg); }
main { max-width: 1000px; margin: 0 auto; padding: 24px 16px; }
h1 { margin: 0 0 4px; font-size: 22px; }
.meta { color: var(--dim); margin: 0 0 16px; }
.bar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 20px; }
.pill { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 13px; font-weight: 600; color: #fff; }
.passed { background: var(--pass); } .failed, .error { background: var(--fail); } .skipped { background: var(--skip); }
.running, .waiting { background: var(--run); }
button { font: inherit; padding: 4px 14px; border-radius: 6px; border: 1px solid var(--line); background: var(--card);
         color: var(--fg); cursor: pointer; margin-left: auto; }
section { background: var(--card); border: 1px solid var(--line); border-radius: 8px; margin-bottom: 16px; overflow: hidden; }
section h2 { margin: 0; padding: 10px 14px; font-size: 15px; border-bottom: 1px solid var(--line); }
section h2 small { color: var(--dim); font-weight: normal; margin-left: 8px; }
table { width: 100%; border-collapse: collapse; }
td { padding: 8px 14px; border-top: 1px solid var(--line); vertical-align: top; }
tr:first-child td { border-top: 0; }
td.status { width: 90px; } td.time { width: 70px; color: var(--dim); text-align: right; font-variant-numeric: tabular-nums; }
.name { font-weight: 600; } .desc { color: var(--dim); }
pre { white-space: pre-wrap; margin: 6px 0 0; font-size: 12px; color: var(--fail); }
.runtimes td:first-child { width: 140px; font-weight: 600; }
"""


def page():
    with lock:
        s = json.loads(json.dumps(state))
    groups = {}
    for check in s["checks"]:
        groups.setdefault((check["group"], check["group_description"]), []).append(check)
    counts = " ".join(f'<span class="pill {k}">{v} {k}</span>' for k, v in s["summary"].items()
                      if isinstance(v, int) and v)
    error = s["summary"].get("error", "")
    sections = []
    for (group, description), checks in groups.items():
        rows = "".join(
            f'<tr><td class="status"><span class="pill {c["status"]}">{c["status"]}</span></td>'
            f'<td><div class="name">{html.escape(c["name"])}</div><div class="desc">{html.escape(c["description"])}</div>'
            + (f'<pre>{html.escape(c["detail"])}</pre>' if c["status"] in ("failed", "error") else "")
            + (f'<div class="desc">{html.escape(c["detail"])}</div>' if c["status"] == "skipped" else "")
            + f'</td><td class="time">{c["seconds"]:.2f}s</td></tr>'
            for c in checks)
        sections.append(f'<section><h2>{html.escape(group)}<small>{html.escape(description)}</small></h2>'
                        f'<table>{rows}</table></section>')
    runtime_rows = "".join(f"<tr><td>{html.escape(k)}</td><td>{html.escape(v)}</td></tr>" for k, v in s["runtimes"].items())
    refresh = '<meta http-equiv="refresh" content="2">' if s["status"] in ("running", "waiting") else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">{refresh}
<title>Arcade checks</title><style>{STYLE}</style></head><body><main>
<h1>Arcade integration checks</h1>
<p class="meta">Against {html.escape(BASE)} · started {s["started"] or "–"} · finished {s["finished"] or "–"}</p>
<div class="bar"><span class="pill {s["status"]}">{s["status"]}</span>{counts}
<form method="post" action="/run"><button>Run again</button></form></div>
{f'<p class="pill failed">{html.escape(error)}</p>' if error else ""}
{"".join(sections)}
{f'<section class="runtimes"><h2>Runtimes<small>what each service reports: the image release it runs on</small></h2><table>{runtime_rows}</table></section>' if runtime_rows else ""}
</main></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self._send(200, page(), "text/html; charset=utf-8")
        elif self.path == "/results.json":
            with lock:
                self._send(200, json.dumps(state, indent=2), "application/json")
        elif self.path == "/health":
            self._send(200, '{"status":"ok"}', "application/json")
        else:
            self._send(404, '{"detail":"not found"}', "application/json")

    def do_POST(self):
        if self.path != "/run":
            return self._send(404, '{"detail":"not found"}', "application/json")
        threading.Thread(target=run_suite, daemon=True).start()
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def log_message(self, fmt, *args):
        if "/health" not in (args[0] if args else ""):
            super().log_message(fmt, *args)


if __name__ == "__main__":
    threading.Thread(target=run_suite, daemon=True).start()
    print(f"arcade checks on :{PORT}, testing {BASE}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
