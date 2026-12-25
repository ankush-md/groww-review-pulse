import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.app import make

class handler(make("generate"), BaseHTTPRequestHandler):
    pass
