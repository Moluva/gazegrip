"""Live preview: a tiny MJPEG HTTP server plus a browser page.

``gazegrip watch`` opens the page; ``gazegrip serve --preview`` starts it next to
the MCP server so you can watch what the agent sees while it works.
"""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

from .core.context import Context

_PAGE = """<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>gazegrip - live</title>
<style>
  :root { color-scheme: dark; }
  * { box-sizing: border-box; }
  body { margin: 0; background: #0b0d10; color: #e6e6e6;
         font: 13px/1.4 ui-sans-serif, system-ui, "Segoe UI", sans-serif; }
  header { display: flex; gap: 18px; align-items: center; padding: 8px 14px;
           border-bottom: 1px solid #1e242c; background: #10141a; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: #35d07f;
         box-shadow: 0 0 8px #35d07f; animation: pulse 2s infinite; }
  @keyframes pulse { 50% { opacity: .35 } }
  .label { color: #7c8794; }
  .value { color: #d7e2ee; font-variant-numeric: tabular-nums; }
  main { padding: 10px; display: grid; place-items: center; }
  img { max-width: 100%; border-radius: 6px; border: 1px solid #1e242c; }
</style>
</head>
<body>
<header>
  <span class="dot"></span>
  <span><span class="label">cursor</span> <span class="value" id="cursor">-</span></span>
  <span><span class="label">fps</span> <span class="value" id="fps">-</span></span>
  <span><span class="label">window</span> <span class="value" id="window">-</span></span>
</header>
<main><img id="live" src="/stream" alt="live screen"></main>
<script>
  let last = 0, frames = 0;
  const live = document.getElementById('live');
  live.addEventListener('load', () => { frames++; });
  setInterval(async () => {
    try {
      const state = await (await fetch('/state')).json();
      document.getElementById('cursor').textContent = state.cursor.join(', ');
      document.getElementById('fps').textContent = state.fps;
      document.getElementById('window').textContent = state.window || '-';
    } catch (e) {}
  }, 1000);
</script>
</body>
</html>
"""


class _Handler(BaseHTTPRequestHandler):
    server_version = "gazegrip-watch"
    protocol_version = "HTTP/1.1"

    # silence per-request logging
    def log_message(self, *_args: Any) -> None:  # noqa: D102
        return

    @property
    def ctx(self) -> Context:
        return self.server.ctx  # type: ignore[attr-defined]

    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, "text/html; charset=utf-8", _PAGE.encode("utf-8"))
        elif path == "/state":
            self._state()
        elif path == "/snapshot.jpg":
            self._snapshot()
        elif path == "/stream":
            self._stream()
        else:
            self._send(404, "text/plain; charset=utf-8", b"not found")

    def _state(self) -> None:
        try:
            x, y = self.ctx.pointer.position()
        except Exception:
            x = y = -1
        focused = ""
        try:
            focused = next((w.title for w in self.ctx.windows.list() if w.focused), "")
        except Exception:
            pass
        body = json.dumps(
            {
                "cursor": [x, y],
                "fps": getattr(self.server, "fps", 0),  # type: ignore[attr-defined]
                "window": focused,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        self._send(200, "application/json; charset=utf-8", body)

    def _snapshot(self) -> None:
        capture = self.ctx.screen.capture(
            monitor=0,
            max_width=getattr(self.server, "max_width", 1280),  # type: ignore[attr-defined]
            mime="image/jpeg",
        )
        self._send(200, "image/jpeg", capture.data)

    def _stream(self) -> None:
        fps = max(1, int(getattr(self.server, "fps", 5)))  # type: ignore[attr-defined]
        interval = 1.0 / fps
        boundary = "gazegripframe"
        self.send_response(200)
        self.send_header(
            "Content-Type", f"multipart/x-mixed-replace; boundary={boundary}"
        )
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        try:
            while True:
                started = time.monotonic()
                try:
                    capture = self.ctx.screen.capture(
                        monitor=0,
                        max_width=getattr(self.server, "max_width", 1280),  # type: ignore[attr-defined]
                        mime="image/jpeg",
                    )
                    frame = capture.data
                except Exception:
                    time.sleep(interval)
                    continue

                header = (
                    f"--{boundary}\r\n"
                    f"Content-Type: image/jpeg\r\n"
                    f"Content-Length: {len(frame)}\r\n\r\n"
                ).encode("ascii")
                self.wfile.write(header)
                self.wfile.write(frame)
                self.wfile.write(b"\r\n")
                self.wfile.flush()

                elapsed = time.monotonic() - started
                if elapsed < interval:
                    time.sleep(interval - elapsed)
        except (BrokenPipeError, ConnectionResetError, OSError):
            return


class _WatchHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, ctx: Context, fps: int, max_width: int) -> None:
        super().__init__(address, _Handler)
        self.ctx = ctx
        self.fps = max(1, int(fps))
        self.max_width = int(max_width)


class WatchServer:
    def __init__(
        self,
        ctx: Context,
        host: str = "127.0.0.1",
        port: int = 8765,
        fps: int = 5,
        max_width: int = 1280,
    ) -> None:
        self._httpd = _WatchHTTPServer((host, port), ctx, fps, max_width)
        self._thread: threading.Thread | None = None
        actual_port = self._httpd.server_address[1]
        self.url = f"http://{host}:{actual_port}/"

    def start(self) -> WatchServer:
        self._thread = threading.Thread(
            target=self._httpd.serve_forever, name="gazegrip-watch", daemon=True
        )
        self._thread.start()
        return self

    def serve_forever(self) -> None:
        try:
            self._httpd.serve_forever()
        finally:
            self._httpd.server_close()

    def stop(self) -> None:
        try:
            self._httpd.shutdown()
        except Exception:
            pass
        try:
            self._httpd.server_close()
        except Exception:
            pass
