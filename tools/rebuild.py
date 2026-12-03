"""Re-encrypt the phone app with the stored data key, without a browser or password.

Usage (from Downloads):  python war-situation-app/tools/rebuild.py [--check]
  --check   only decrypt the current docs/vault.json with the data key and report

Needs the `cryptography` package (installed with pip --user, so do not run with -I).
"""
import base64
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from serve_build import plaintext_app  # noqa: E402

VAULT = ROOT / "docs" / "vault.json"
KEYF = ROOT / "tools" / ".datakey"


def main():
    dk = base64.b64decode(KEYF.read_text(encoding="ascii").strip())
    v = json.loads(VAULT.read_text(encoding="utf-8"))
    aes = AESGCM(dk)
    if "--check" in sys.argv:
        html = aes.decrypt(base64.b64decode(v["iv"]), base64.b64decode(v["ct"]), None).decode("utf-8")
        print("OK decrypt", len(html), "chars, built", v.get("built"), "| has data:", "const WEAPONS=" in html)
        return
    html = plaintext_app()
    assert "const WEAPONS=" in html and "/*__DATA__*/" not in html, "data was not inserted"
    iv = os.urandom(12)
    ct = aes.encrypt(iv, html.encode("utf-8"), None)
    v["iv"] = base64.b64encode(iv).decode("ascii")
    v["ct"] = base64.b64encode(ct).decode("ascii")
    v["built"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    VAULT.write_text(json.dumps(v), encoding="utf-8")
    # verify round trip
    back = aes.decrypt(iv, ct, None).decode("utf-8")
    assert back == html
    print("OK rebuilt", len(html), "chars ->", VAULT.name, v["built"])


if __name__ == "__main__":
    main()
