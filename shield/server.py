"""A tiny web server for Shield Console. Python's built-in tools only.

It listens on 127.0.0.1 (your own computer) and serves two things:
  GET  /          the one page
  POST /api/run   run a message through the real assistant, return the decisions
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .core import run_console

PAGE = Path(__file__).with_name("page.html")
MAX_BODY = 100_000  # bytes; plenty for a pasted message


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        else:
            self._send(404, b"Not found", "text/plain")

    def do_POST(self) -> None:
        if self.path != "/api/run":
            self._send(404, b"Not found", "text/plain")
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > MAX_BODY:
                raise ValueError("message too long")
            data = json.loads(self.rfile.read(size) or b"{}")
            report = run_console(
                str(data.get("message", "")),
                data.get("customer_id") or None,
                [str(key) for key in data.get("approved", [])],
                [lead for lead in data.get("leads", []) if isinstance(lead, dict)],
            )
        except (ValueError, TypeError) as problem:
            self._send(400, json.dumps({"error": str(problem)}).encode(), "application/json")
            return
        self._send(200, json.dumps(report).encode(), "application/json")

    def log_message(self, format, *args) -> None:  # keep the terminal quiet
        pass


def serve(port: int = 8765) -> None:
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"Shield Console is running: open http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    serve()
