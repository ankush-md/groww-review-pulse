"""Local server: python serve.py  ->  http://localhost:8841"""
import os, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R = Path(__file__).resolve().parent
if (R / ".env").exists():
    for l in (R / ".env").read_text("utf8").splitlines():
        if "=" in l and not l.startswith("#"): os.environ.setdefault(*l.strip().split("=", 1))
from core.app import make
class H(make(None), SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): SimpleHTTPRequestHandler.__init__(self, *a, directory=str(R / "public"), **k)
    def do_GET(self): SimpleHTTPRequestHandler.do_GET(self)
port = int(sys.argv[1]) if len(sys.argv) > 1 else 8841
print(f"http://localhost:{port}"); ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
