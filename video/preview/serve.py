"""Static file server with HTTP Range support, so the video can scrub.

    python3 preview/serve.py [port]      (default 12000)

Serves the `video/` directory, so the preview page lives at /preview/.
"""

import os
import re
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TYPES = {".html": "text/html; charset=utf-8", ".mp4": "video/mp4",
         ".srt": "text/plain; charset=utf-8", ".png": "image/png",
         ".jpg": "image/jpeg", ".css": "text/css", ".js": "text/javascript",
         ".md": "text/plain; charset=utf-8", ".sh": "text/plain; charset=utf-8"}
RANGE = re.compile(r"bytes=(\d*)-(\d*)")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def resolve(self, path):
        path = path.split("?")[0].split("#")[0]
        if path.endswith("/"):
            path += "index.html"
        full = os.path.normpath(os.path.join(ROOT, path.lstrip("/")))
        if not full.startswith(ROOT) or not os.path.isfile(full):
            return None
        return full

    def do_HEAD(self):
        self.respond(False)

    def do_GET(self):
        self.respond(True)

    def respond(self, send_body):
        full = self.resolve(self.path)
        if not full:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        size = os.path.getsize(full)
        ctype = TYPES.get(os.path.splitext(full)[1].lower(),
                          "application/octet-stream")
        start, end = 0, size - 1
        m = RANGE.match(self.headers.get("Range", "") or "")
        partial = False
        if m and size:
            partial = True
            if m.group(1):
                start = int(m.group(1))
                if m.group(2):
                    end = min(int(m.group(2)), size - 1)
            else:  # suffix range: last N bytes
                start = max(0, size - int(m.group(2) or 0))
        if start >= size:
            self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
            self.send_header("Content-Range", f"bytes */{size}")
            self.end_headers()
            return
        length = end - start + 1
        self.send_response(HTTPStatus.PARTIAL_CONTENT if partial else HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        if partial:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if not send_body:
            return
        with open(full, "rb") as f:
            f.seek(start)
            left = length
            while left > 0:
                chunk = f.read(min(65536, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 12000
    print(f"serving {ROOT} on http://0.0.0.0:{port}/preview/")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
