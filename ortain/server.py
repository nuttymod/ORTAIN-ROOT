import argparse
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sys
import threading
from urllib.parse import urlparse, parse_qs
from .core import Workspace
from . import __version__
from .games import GAMES, profile, validate_mod

EDITOR = Path(__file__).with_name("editor.html")

def create_server(root, port=4318, token=None, *, editor=None, game="auto", entry=None):
    workspace = Workspace(root)
    target = profile(workspace, game, entry)
    token = token or secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def send(self, code, value, kind="application/json"):
            raw = json.dumps(value).encode() if kind == "application/json" else value
            self.send_response(code)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(len(raw)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers()
            self.wfile.write(raw)
        def do_GET(self): self.handle_request()
        def do_POST(self): self.handle_request()
        def handle_request(self):
            parsed = urlparse(self.path)
            if self.command == "GET" and parsed.path == "/":
                return self.send(200, editor if editor is not None else EDITOR.read_bytes(), "text/html; charset=utf-8")
            if not hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+token):
                return self.send(401,{"error":"Bearer token required"})
            if self.headers.get("Origin") and self.headers["Origin"] != "http://127.0.0.1:"+str(self.server.server_port):
                return self.send(403,{"error":"Origin rejected"})
            try:
                body = {}
                if self.command == "POST":
                    length = int(self.headers.get("Content-Length","0"))
                    if not 0 < length <= 8_000_000: raise ValueError("Invalid body size")
                    body = json.loads(self.rfile.read(length))
                if self.command == "GET" and parsed.path == "/api/files": result = workspace.files()
                elif self.command == "GET" and parsed.path == "/api/file": result = workspace.read(parse_qs(parsed.query)["path"][0])
                elif self.command == "POST" and parsed.path == "/api/file":
                    validate_mod(workspace, target, body["path"], body["text"])
                    result = workspace.write(body["path"],body["text"],body["sha256"])
                elif self.command == "POST" and parsed.path == "/api/restore": result = workspace.restore(body["backup"])
                elif self.command == "POST" and parsed.path == "/api/cache/clear":
                    with workspace.lock: workspace.cache.clear()
                    result = {"cleared":True}
                elif self.command == "GET" and parsed.path == "/api/status": result = {"name":"ORTAIN-ROOT-INFINITE","version":__version__,"game":target,"scope":"game-directory"}
                else: return self.send(404,{"error":"Unknown route"})
                self.send(200,result)
            except (ValueError, OSError, KeyError, TypeError) as exc: self.send(400,{"error":str(exc)})
    server = ThreadingHTTPServer(("127.0.0.1",port),Handler)
    return server, token

def main(*, editor=None):
    parser = argparse.ArgumentParser(description="ORTAIN ROOT local game editor")
    parser.add_argument("game_root")
    parser.add_argument("--game", choices=["auto", *GAMES], default="auto")
    parser.add_argument("--port",type=int,default=4318)
    parser.add_argument("--game-session", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    server, token = create_server(args.game_root, args.port, editor=editor, game=args.game)
    url = f"http://127.0.0.1:{server.server_port}/"
    if args.game_session:
        def watch_game():
            sys.stdin.buffer.read(1)
            server.shutdown()
        threading.Thread(target=watch_game, daemon=True).start()
        print(f"{url}#{token}", flush=True)
    else:
        print(f"Editor: {url}\nSession token: {token}", flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__ == "__main__": main()
