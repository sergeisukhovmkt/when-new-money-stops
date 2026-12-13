"""Small SEC client. Open endpoints (search, submissions) work with a generic client name. The filing archive on www.sec.gov
requires a declared contact: set the environment variable SEC_CONTACT yourself, e.g. "Lab name name@example.org". It is never stored here."""
import json, os, time, urllib.error, urllib.request, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
GENERIC = "research-script/1.0"
_last = [0.0]

def contact():
    v = os.environ.get("SEC_CONTACT")
    if not v and os.name == "nt":           # a user-level variable set after this process tree was started
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k: v = winreg.QueryValueEx(k, "SEC_CONTACT")[0]
        except OSError: v = None
    return v

def get(url, tries=4):
    """One polite request, at most five per second."""
    archive = url.startswith("https://www.sec.gov/")
    ua = contact() if archive else GENERIC
    if not ua: raise SystemExit("SEC_CONTACT is not set: the SEC archive needs a declared contact")
    for i in range(tries):
        time.sleep(max(0, .2 - (time.time() - _last[0]))); _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip"}), timeout=60) as r:
                b = r.read(); return zlib.decompress(b, 31) if r.headers.get("Content-Encoding") == "gzip" else b
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or i == tries - 1: raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1: raise
        time.sleep(2 ** (i + 1))

def cached(url, path):
    """Fetch once; later calls read the saved copy."""
    p = RAW / path
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True); b = get(url); t = p.with_name(p.name + ".part"); t.write_bytes(b); t.replace(p)
    return p.read_bytes()
