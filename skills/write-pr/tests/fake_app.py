"""A fake GitHub App API for the tests: a local HTTP server answering what app_token.py asks (installations, the
installation's access token, the bot's user), plus a throwaway RSA key and app.json. No network. It checks each App
request's JWT against the key's public half and records every request (method, path, body, whether the JWT was right).
"""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

TOKEN = "ghs_FAKETOKEN0123456789"
SLUG, CLIENT_ID, BOT_ID = "acme-bot", "Iv1.fake", 4242


class FakeApp:
    def __init__(self, folder, owner="acme"):
        self.owner, self.requests = owner, []
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.public = key.public_key()
        self.key_path = os.path.join(folder, "app.pem")
        fd = os.open(self.key_path, os.O_WRONLY | os.O_CREAT, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                      serialization.NoEncryption()))
        self.config = os.path.join(folder, "app.json")
        with open(self.config, "w", encoding="utf-8") as f:
            json.dump({"id": 1, "slug": SLUG, "client_id": CLIENT_ID, "name": SLUG, "key": self.key_path,
                       "owner": owner}, f)
        app = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def handle_any(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n)) if n else None
                ok = False
                auth = self.headers.get("Authorization", "")
                if auth.startswith("Bearer "):
                    try:
                        jwt.decode(auth[7:], app.public, algorithms=["RS256"], issuer=CLIENT_ID)
                        ok = True
                    except jwt.PyJWTError:
                        pass
                app.requests.append({"method": self.command, "path": self.path, "body": body, "jwt_ok": ok})
                path = self.path.split("?")[0]
                if path == "/app/installations":
                    out, code = [{"id": 7, "account": {"login": "other"}}, {"id": 8, "account": {"login": app.owner}}], 200
                elif path == "/app/installations/8/access_tokens" and self.command == "POST":
                    out, code = {"token": TOKEN}, 201
                elif path == f"/users/{SLUG}%5Bbot%5D":
                    out, code = {"id": BOT_ID}, 200
                else:
                    out, code = {"message": "not found"}, 404
                if path.startswith("/app/") and not ok:
                    out, code = {"message": "bad jwt"}, 401
                data = json.dumps(out).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = handle_any

        self.server = HTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def env(self):
        return {"APPZ_APP": self.config, "APPZ_API": self.url}

    def close(self):
        self.server.shutdown()
        self.server.server_close()
