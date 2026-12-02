"""A thin standard-library HTTP server: static files from web/ plus a JSON API.

All real work happens in api.py; this file only moves JSON in and out.
It binds to 127.0.0.1 only, so nothing on the network can reach it.
"""

from __future__ import annotations

import json
import os
import socket
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from . import api

HOST = "127.0.0.1"          # normal use: only this computer can connect
PUBLIC_HOST = "0.0.0.0"     # hosting mode (e.g. Render): accept visitors from the internet
WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
MAX_BODY = 2_000_000  # 2 MB is far more than any teaching graph needs


class Handler(SimpleHTTPRequestHandler):
    # Windows sometimes maps .js to text/plain, which breaks ES modules.
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".css": "text/css",
        ".svg": "image/svg+xml",
        ".html": "text/html",
    }

    public = False  # True in hosting mode: big graphs are refused so one visitor cannot hog the server

    def log_message(self, format: str, *args) -> None:  # noqa: A002 - stdlib signature
        return  # keep the console quiet during the demo

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict | None:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            return None
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None
        return payload if isinstance(payload, dict) else None

    def do_GET(self) -> None:  # noqa: N802 - stdlib naming
        if self.path == "/api/samples":
            self._send_json({"ok": True, "samples": api.list_samples()})
            return
        if self.path.startswith("/api/"):
            self._send_json({"ok": False, "error": "unknown endpoint"}, 404)
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802 - stdlib naming
        payload = self._read_json()
        if payload is None:
            self._send_json({"ok": False, "error": "request body must be a JSON object"}, 400)
            return
        text = str(payload.get("text", ""))
        if self.public and self.path in ("/api/parse", "/api/run"):
            problem = api.public_size_problem(text)
            if problem:
                self._send_json({"ok": False, "error": problem})
                return
        if self.path == "/api/parse":
            self._send_json(api.parse_graph(text))
        elif self.path == "/api/run":
            result = api.run_algorithm(
                text,
                str(payload.get("algo", "bfs")),
                payload.get("start") or None,
                str(payload.get("repr", "list")),
                str(payload.get("scope", "forest")),
            )
            self._send_json(result)
        elif self.path == "/api/random":
            seed = payload.get("seed")
            self._send_json(api.make_random_graph(
                payload.get("n", 8), payload.get("m", 10), payload.get("directed", True),
                payload.get("connected", False), payload.get("dag", False),
                int(seed) if isinstance(seed, (int, float)) else None))
        elif self.path == "/api/benchmark":
            sizes = payload.get("sizes")
            self._send_json(api.benchmark(
                str(payload.get("algo", "dfs")),
                sizes if isinstance(sizes, list) and not self.public else None,
                payload.get("edges_per_vertex", 2.0), payload.get("directed", True)))
        else:
            self._send_json({"ok": False, "error": "unknown endpoint"}, 404)


def find_free_port(start: int = 8765, attempts: int = 50) -> int:
    """First port >= start that we can bind on 127.0.0.1."""
    for port in range(start, start + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind((HOST, port))
            except OSError:
                continue
            return port
    raise RuntimeError(f"no free port found between {start} and {start + attempts - 1}")


def make_server(port: int, public: bool = False) -> ThreadingHTTPServer:
    """Local mode (default) binds 127.0.0.1. Hosting mode binds 0.0.0.0 and limits graph size."""
    handler_class = type("PublicHandler", (Handler,), {"public": True}) if public else Handler
    handler = partial(handler_class, directory=WEB_DIR)
    return ThreadingHTTPServer((PUBLIC_HOST if public else HOST, port), handler)
