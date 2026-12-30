import json, os
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .core import ROOT
from . import task1_sdk_setup as t1, task2_tool_use as t2, task3_stop_reasons as t3
from . import task4_long_context as t4, task5_cross_diff as t5

TASKS = {"task1": lambda p: t1.run(p), "task2": lambda p: t2.run(p),
         "task3": lambda p: t3.run(), "task4": lambda p: t4.run(), "task5": lambda p: t5.run()}

class Handler(BaseHTTPRequestHandler):
    def send(self, code: int, body: bytes, kind: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if urlsplit(self.path).path == "/":
            self.send(200, (ROOT / "web" / "index.html").read_bytes(), "text/html")
        else:
            self.send(404, b"not found", "text/plain")

    def do_POST(self) -> None:
        try:
            if self.headers.get("Content-Type") != "application/json":
                raise ValueError("JSON requests only")
            size = int(self.headers.get("Content-Length", 0))
            if size > 10_000:
                raise ValueError("request too large")
            data = json.loads(self.rfile.read(size))
            result, code = {"result": TASKS[data["task"]](str(data.get("prompt", "")))}, 200
        except Exception as e:
            result, code = {"error": f"{type(e).__name__}: {e}"}, 400
        self.send(code, json.dumps(result).encode(), "application/json")

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"Open http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
