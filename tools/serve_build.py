"""Local build server for the encrypted war-situation phone app.

Runs only on 127.0.0.1.

Envelope encryption:
  * a random 256-bit data key (DK) encrypts the app (AES-256-GCM);
  * the password, typed only in the browser, derives a key (PBKDF2-SHA256)
    that wraps the DK.  The password never reaches this server.
  * tools/.datakey keeps the DK on this PC only (git-ignored), so the content
    can be refreshed later without typing the password again.

Usage:  python -I tools/serve_build.py [port]   (from the war-situation-app folder)
  /build        set or change the password, or refresh the content
  /build?auto=1 refresh the content with the stored data key (no password)
  /docs/        the app as it will be published (lock screen)
  /docs/dev     the plaintext app, for local testing only
"""
import base64
import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
KEYF = ROOT / "tools" / ".datakey"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8806
sys.path.insert(0, str(ROOT / "tools"))
from extract import data_js  # noqa: E402


def plaintext_app() -> str:
    html = (ROOT / "src" / "app.html").read_text(encoding="utf-8")
    js = data_js().replace("</script", "<\\/script")
    return html.replace("/*__DATA__*/", js, 1)


def b64ok(s, n=None):
    raw = base64.b64decode(s, validate=True)
    return n is None or len(raw) == n


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/build"):
            return self._send(200, (ROOT / "tools" / "build.html").read_bytes(), "text/html; charset=utf-8")
        if p == "/plain":
            return self._send(200, plaintext_app(), "text/plain; charset=utf-8")
        if p == "/docs/dev":
            return self._send(200, plaintext_app(), "text/html; charset=utf-8")
        if p == "/key":
            if not KEYF.exists() or not (DOCS / "vault.json").exists():
                return self._send(404, "{}", "application/json")
            v = json.loads((DOCS / "vault.json").read_text(encoding="utf-8"))
            hdr = {k: v[k] for k in ("kdf", "iter", "salt", "wiv", "wk")}
            hdr["dk"] = KEYF.read_text(encoding="ascii").strip()
            return self._send(200, json.dumps(hdr), "application/json")
        if p == "/docs":
            self.send_response(301); self.send_header("Location", "/docs/"); self.end_headers(); return
        if p == "/docs/":
            return self._send(200, (DOCS / "index.html").read_bytes(), "text/html; charset=utf-8")
        if p.startswith("/docs/"):
            f = (DOCS / p[len("/docs/"):]).resolve()
            if DOCS in f.parents and f.is_file():
                ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                if f.suffix == ".webmanifest":
                    ctype = "application/manifest+json"
                if f.suffix == ".js":
                    ctype = "text/javascript"
                return self._send(200, f.read_bytes(), ctype)
        self._send(404, "not found", "text/plain")

    def do_POST(self):
        if self.path != "/save":
            return self._send(404, "not found", "text/plain")
        n = int(self.headers.get("Content-Length", "0"))
        if n <= 0 or n > 40_000_000:
            return self._send(400, "bad size", "text/plain")
        try:
            obj = json.loads(self.rfile.read(n))
            v = obj["vault"]
            assert set(v) == {"v", "kdf", "iter", "salt", "wiv", "wk", "iv", "ct", "built"}
            assert v["v"] == 2 and v["kdf"] == "PBKDF2-SHA256" and int(v["iter"]) >= 300_000
            assert b64ok(v["salt"], 16) and b64ok(v["wiv"], 12) and b64ok(v["iv"], 12)
            assert b64ok(v["wk"], 48) and b64ok(v["ct"])
            dk = obj.get("dk")
            if dk is not None:
                assert b64ok(dk, 32)
        except Exception:
            return self._send(400, "invalid payload", "text/plain")
        (DOCS / "vault.json").write_text(json.dumps(v), encoding="utf-8")
        if dk is not None:
            KEYF.write_text(dk, encoding="ascii")
        self._send(200, json.dumps({"ok": True, "bytes": n}), "application/json")

    def log_message(self, fmt, *args):
        sys.stderr.write("[build] " + (fmt % args) + "\n")


if __name__ == "__main__":
    print(f"Build server: http://127.0.0.1:{PORT}/build   (app: /docs/ , plaintext test: /docs/dev)")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
