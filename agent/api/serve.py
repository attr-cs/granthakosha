#!/usr/bin/env python3
"""Serve the static Granthakosha API locally with CORS headers.

Usage:
  python agent/api/serve.py                 # http://127.0.0.1:8787/api/v1/
  python agent/api/serve.py --port 9000 --dir agent/api/v1
  python agent/api/serve.py --dir agent/fixtures

Routes:
  /api/v1/<file>   -> <dir>/<file>
  /<file>          -> <dir>/<file>
  /api/v1/         -> <dir>/index.json
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

AGENT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DIR = AGENT_DIR / "api" / "v1"

CONTENT_TYPES = {
    ".json": "application/json; charset=utf-8",
    ".jsonl": "application/x-ndjson; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "GranthakoshaAPI/1.0"
    root: Path = DEFAULT_DIR

    def log_message(self, fmt, *args):
        if getattr(self.server, "verbose", False):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, status: int, body: bytes, content_type: str, head_only: bool = False):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Cache-Control", "public, max-age=300")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def _resolve(self, raw_path: str):
        path = unquote(urlsplit(raw_path).path)
        if path.startswith("/api/v1/"):
            rel = path[len("/api/v1/"):]
        elif path == "/api/v1":
            rel = ""
        else:
            rel = path.lstrip("/")
        if rel in ("", "/"):
            rel = "index.json"
        candidate = (self.root / rel).resolve()
        root = self.root.resolve()
        if candidate != root and root not in candidate.parents:
            return None
        return candidate

    def do_OPTIONS(self):
        self._send(204, b"", "text/plain; charset=utf-8")

    def do_HEAD(self):
        self._handle(head_only=True)

    def do_GET(self):
        self._handle(head_only=False)

    def _handle(self, head_only: bool):
        target = self._resolve(self.path)
        if target is None:
            self._send(403, b'{"error":"forbidden"}', "application/json; charset=utf-8", head_only)
            return
        if target.is_dir():
            target = target / "index.json"
        if not target.is_file():
            body = json.dumps({"error": "not found", "path": urlsplit(self.path).path}).encode("utf-8")
            self._send(404, body, "application/json; charset=utf-8", head_only)
            return
        ctype = CONTENT_TYPES.get(target.suffix.lower()) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        try:
            body = target.read_bytes()
        except OSError as exc:
            self._send(500, json.dumps({"error": str(exc)}).encode("utf-8"), "application/json; charset=utf-8", head_only)
            return
        self._send(200, body, ctype, head_only)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Serve the static Granthakosha API with CORS.")
    ap.add_argument("--dir", default=str(DEFAULT_DIR), help="API directory to serve (default agent/api/v1)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)

    root = Path(args.dir).resolve()
    if not root.is_dir():
        print(f"error: directory not found: {root}", file=sys.stderr)
        return 2
    Handler.root = root
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    httpd.verbose = args.verbose
    print(f"Granthakosha API: http://{args.host}:{args.port}/api/v1/  (serving {root})", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
