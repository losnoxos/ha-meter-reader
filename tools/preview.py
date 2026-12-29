"""Run the M100 editor on loopback. Photos and results only live in memory."""

import base64
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "custom_components" / "meter_reader"))
from profiles import analyze  # noqa: E402
from profiles.layout import normalize  # noqa: E402

HOST = "127.0.0.1"
PORT = 8766
ADDRESS = f"{HOST}:{PORT}"
BUSY = threading.Lock()


def preview(jpeg, points):
    profile = normalize(points)
    result = analyze(jpeg, "heitland_m100", calibration=profile)
    return dict(
        reason=result.reason,
        litres=result.litres,
        exact=result.exact,
        overlay=base64.b64encode(result.overlay).decode("ascii")
        if result.overlay
        else None,
        profile=profile if result.litres is not None else None,
    )


class Editor(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass

    def reply(self, status, data=b"", mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if self.headers.get("Host") != ADDRESS or self.path != "/":
            return self.reply(404)
        self.reply(
            200,
            Path(__file__).with_name("layout.html").read_bytes(),
            "text/html; charset=utf-8",
        )

    def do_POST(self):
        if (
            self.path != "/preview"
            or self.headers.get("Host") != ADDRESS
            or self.headers.get("Origin") != "http://" + ADDRESS
            or self.headers.get("Content-Type") != "image/jpeg"
            or self.headers.get("Transfer-Encoding")
        ):
            return self.reply(403)
        if not BUSY.acquire(blocking=False):
            return self.reply(429)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            coords = self.headers.get("X-Points", "")
            if not 0 < size <= 2097152 or len(coords) > 256:
                return self.reply(400)
            points = json.loads(coords)
            raw = self.rfile.read(size)
            if len(raw) != size:
                return self.reply(400)
            data = preview(raw, points)
            self.reply(200, json.dumps(data).encode())
        except (ValueError, TypeError, OverflowError):
            self.reply(422)
        except OSError:
            self.reply(400)
        finally:
            BUSY.release()


if __name__ == "__main__":
    with ThreadingHTTPServer((HOST, PORT), Editor) as server:
        print(f"http://{ADDRESS}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
