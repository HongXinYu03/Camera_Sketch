"""Unified HTTP backend entrypoint for Surveyor, Navigator, and Director services."""
from __future__ import annotations

import argparse
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .director import router as director_router
from .navigator import router as navigator_router
from .surveyor import router as surveyor_router
from .surveyor.stage_loader import STAGE_REGISTRY


class UnifiedBackendHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            # Client aborted a superseded in-flight request (e.g. rapid slider drag); safe to ignore.
            pass

    def _send_bytes(self, status: int, data: bytes, content_type: str) -> None:
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_OPTIONS(self) -> None:
        self._send_json(200, {"ok": True})

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/health":
            self._send_json(
                200,
                {
                    "ok": True,
                    "service": "siggraph27-unified-backend",
                    "modules": ["surveyor", "navigator", "director"],
                    "scenes": STAGE_REGISTRY.list_scenes(),
                },
            )
            return

        if path.startswith("/surveyor/scene/") and path.endswith("/image"):
            sid = path.removeprefix("/surveyor/scene/").removesuffix("/image").strip("/")
            try:
                sc = STAGE_REGISTRY.get(sid, "auto")
                img_path = sc.image_path
                if not img_path.exists():
                    self._send_json(404, {"error": f"Image not found: {img_path}"})
                    return
                ctype = mimetypes.guess_type(str(img_path))[0] or "image/png"
                self._send_bytes(200, img_path.read_bytes(), ctype)
            except FileNotFoundError as err:
                self._send_json(404, {"error": str(err)})
            return

        for handler in (surveyor_router.handle_get, director_router.handle_get):
            result = handler(path)
            if result is not None:
                self._send_json(*result)
                return

        self._send_json(404, {"error": f"Unknown GET endpoint: {path}"})

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        result = navigator_router.handle_post(path, body)
        if result is not None:
            self._send_json(*result)
            return

        self._send_json(404, {"error": f"Unknown POST endpoint: {path}"})


def main() -> None:
    parser = argparse.ArgumentParser(description="Run unified siggraph27 backend server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8105)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), UnifiedBackendHandler)
    print(
        f"[backend] Unified server listening on http://{args.host}:{args.port} "
        f"(modules=surveyor,navigator,director | scenes={STAGE_REGISTRY.list_scenes()})"
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
