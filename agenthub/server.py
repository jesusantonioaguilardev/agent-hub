"""Tiny local web server for the dashboard. Standard library only. Local machine only."""
import http.server
import json
import os
import shutil
import threading
import webbrowser
from urllib.parse import parse_qs, urlparse

from . import collectors

HTML = os.path.join(os.path.dirname(__file__), "dashboard.html")
AGENTS = ["claude", "codex", "opencode", "ollama", "dsh"]


def state(hours):
    sessions = collectors.collect_all(hours)
    agents = {}
    for name in AGENTS:
        agents[name] = dict(name=name, installed=bool(shutil.which(name)), sessions=0, working=0,
                            fresh=0, cached=0, output=0)
    for s in sessions:
        a = agents.setdefault(s["agent"], dict(name=s["agent"], installed=True, sessions=0, working=0,
                                               fresh=0, cached=0, output=0))
        a["sessions"] += 1
        a["working"] += s["status"] == "working"
        a["fresh"] += s["fresh"]
        a["cached"] += s["cached"]
        a["output"] += s["output"]
    return dict(now=__import__("time").time(), hours=hours, agents=list(agents.values()),
                sessions=sessions[:300], ollama_loaded=collectors.ollama_loaded())


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        # The page shows your prompts: refuse anything that is not addressed to localhost
        # (blocks DNS-rebinding attacks from other websites).
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost", "[::1]"):
            return self._send(403, "forbidden", "text/plain")
        url = urlparse(self.path)
        if url.path == "/api/state":
            try:
                hours = float(parse_qs(url.query).get("hours", ["24"])[0])
            except ValueError:
                hours = 24
            return self._send(200, json.dumps(state(min(max(hours, 0.1), 720))), "application/json")
        if url.path in ("/", "/index.html"):
            with open(HTML, "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        self._send(404, "not found", "text/plain")


def serve(port=8787, open_browser=True):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(f"Agent Hub → {url}   (Ctrl+C para salir / to quit)")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
