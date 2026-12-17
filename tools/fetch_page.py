#!/usr/bin/env python3
"""Save one job posting page exactly as the server sends it, so job_check.py can check the real text.

Why: Claude's WebFetch returns a summary of a page, not its text. Hidden blocks and
instruction-like text can only be found in the page itself.

    python tools/fetch_page.py "<url>" --out my/jobs/001

Rules built in (no flag turns them off):
  * GET only, http(s) only, one page, no cookies, no login, an honest user agent.
  * LinkedIn, Bayt, GulfTalent, Indeed and Glassdoor are refused: open them yourself and paste the text.
  * robots.txt is respected. If the site does not allow automated reading, it stops.
  * A CAPTCHA, Cloudflare or other challenge page stops it: it never tries to get past one.
  * Only public addresses (no localhost or private network), at most 5 redirects, each checked again,
    30 seconds and 5 MB at most.
  * Output goes under my/ or the system temp folder only.
  * A URL that contains the user's own name, e-mail or phone (from my/profile) is refused.

Writes <out>/posting-raw.html (or .txt) and <out>/fetch.json. For applicant-system JSON
(Greenhouse, Lever, SmartRecruiters and similar) it also keeps page.json and turns its text
fields into posting-raw.html. Exit codes: 0 saved, 1 refused or blocked, 2 usage or network error.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import ipaddress
import json
import socket
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PRIVATE, ROOT, utf8_console  # noqa: E402
from page_decode import decode_page  # noqa: E402

USER_AGENT = "arab-job-search/1.0 (personal job search; reads one public page)"
BLOCKED_LABELS = {"linkedin", "lnkd", "bayt", "gulftalent", "indeed", "glassdoor"}
MAX_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 5
TIMEOUT = 30
CHALLENGE_MARKERS = ("cf-chl", "challenge-platform", "just a moment...", "attention required! | cloudflare",
                     "g-recaptcha", "h-captcha", "hcaptcha", "px-captcha", "captcha-delivery", "verify you are human",
                     "are you a robot", "enable javascript and cookies to continue")
OPEN_YOURSELF = ("Open the page in your own browser, copy the posting text, and paste it to Claude. "
                 "/ افتح الصفحة في متصفحك وانسخ نص الإعلان والصقه ل\u0640 Claude.")


class Refused(Exception):
    """The page must be opened by the user."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def personal_values() -> list[str]:
    """The user's own name, e-mail and phone, from my/profile, to keep them out of any URL."""
    values = []
    for name in ("profile.en.json", "profile.ar.json"):
        try:
            basics = json.loads((PRIVATE / "profile" / name).read_text(encoding="utf-8-sig")).get("basics") or {}
        except (OSError, ValueError):
            continue
        for key in ("name", "email", "phone"):
            value = str(basics.get(key) or "").strip()
            if key == "phone":
                value = "".join(ch for ch in value if ch.isdigit())
                value = value[-7:] if len(value) >= 7 else ""
            if len(value) >= 4:
                values.append(value.lower())
    return values


def leaks_personal_data(url: str) -> bool:
    plain = urllib.parse.unquote_plus(url).lower()
    digits = "".join(ch for ch in plain if ch.isdigit())
    for value in personal_values():
        if value.isdigit() and value in digits:
            return True
        if not value.isdigit() and (value in plain or value.replace(" ", "+") in plain):
            return True
    return False


def check_url(url: str) -> urllib.parse.SplitResult:
    if leaks_personal_data(url):
        raise Refused("The web address contains your own name, e-mail or phone. Personal data never goes into a URL.")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise Refused(f"Only http and https web addresses are allowed: {url}")
    if parts.username or parts.password:
        raise Refused("Web addresses with a user name or password are not allowed.")
    host = parts.hostname.lower().rstrip(".")
    labels = set(host.split("."))
    if labels & BLOCKED_LABELS:
        raise Refused(f"{host} blocks or forbids automated reading. {OPEN_YOURSELF}")
    try:
        infos = socket.getaddrinfo(host, parts.port or (443 if parts.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise Refused(f"Cannot find {host}: {exc}") from exc
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global:
            raise Refused(f"{host} points to a private or local address ({ip}); only public sites are allowed.")
    return parts


def robots_allows(parts: urllib.parse.SplitResult, url: str) -> bool:
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    parser = urllib.robotparser.RobotFileParser()
    try:
        req = urllib.request.Request(robots_url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            parser.parse(resp.read(512 * 1024).decode("utf-8", errors="replace").splitlines())
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            return False
        return True  # no robots.txt: allowed
    except (urllib.error.URLError, OSError):
        return True
    return parser.can_fetch(USER_AGENT, url)


def looks_like_challenge(status: int, headers, body: bytes) -> bool:
    head = body[:200_000].decode("utf-8", errors="replace").lower()
    if any(m in head for m in CHALLENGE_MARKERS):
        return True
    server = (headers.get("Server") or "").lower() if headers else ""
    return status in (403, 429, 503) and ("cloudflare" in server or "akamai" in server or "captcha" in head)


def get(url: str):
    for _ in range(MAX_REDIRECTS + 1):
        parts = check_url(url)
        if not robots_allows(parts, url):
            raise Refused(f"The site's robots.txt does not allow automated reading of this page. {OPEN_YOURSELF}")
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity",
                                                   "Accept": "text/html,application/json;q=0.9,*/*;q=0.5"})
        try:
            resp = OPENER.open(req, timeout=TIMEOUT)
            status = resp.status
        except urllib.error.HTTPError as exc:
            resp, status = exc, exc.code
        if status in (301, 302, 303, 307, 308):
            location = resp.headers.get("Location")
            resp.close()
            if not location:
                raise Refused("The site redirected without saying where.")
            url = urllib.parse.urljoin(url, location)
            continue
        body = resp.read(MAX_BYTES + 1)
        headers = resp.headers
        resp.close()
        if len(body) > MAX_BYTES:
            raise Refused("The page is larger than 5 MB; this is not a job posting page.")
        if looks_like_challenge(status, headers, body):
            raise Refused(f"The site answered with a CAPTCHA or bot check. It is not bypassed. {OPEN_YOURSELF}")
        return url, status, headers, body
    raise Refused("Too many redirects.")


def json_to_html(data) -> str:
    """Turn applicant-system JSON into an HTML page of its text fields, for posting_guard."""
    lines = []

    def walk(value, key=""):
        if isinstance(value, dict):
            for k, v in value.items():
                walk(v, k)
        elif isinstance(value, list):
            for v in value:
                walk(v, key)
        elif isinstance(value, str) and value.strip():
            lines.append(f"<div>{html.escape(key)}: {html.unescape(value)}</div>")

    walk(data)
    return "<html><body>\n" + "\n".join(lines) + "\n</body></html>\n"


def safe_out(path: Path) -> Path:
    resolved = path.resolve()
    allowed = [PRIVATE.resolve(), Path(tempfile.gettempdir()).resolve()]
    if not any(resolved == a or a in resolved.parents for a in allowed):
        raise Refused(f"--out must be inside {PRIVATE} (or the temp folder), not {resolved}")
    return resolved


def main(argv=None) -> int:
    utf8_console()
    ap = argparse.ArgumentParser(description="Save one public job posting page for job_check.py.")
    ap.add_argument("url")
    ap.add_argument("--out", type=Path, required=True, help="folder, e.g. my/jobs/001")
    args = ap.parse_args(argv)
    try:
        out = safe_out(args.out if args.out.is_absolute() else ROOT / args.out)
        final_url, status, headers, body = get(args.url)
    except Refused as exc:
        print(f"fetch_page: REFUSED. {exc}")
        return 1
    except (urllib.error.URLError, OSError, ValueError) as exc:
        print(f"fetch_page: ERROR. Could not read the page: {exc}")
        return 2
    out.mkdir(parents=True, exist_ok=True)
    ctype = (headers.get("Content-Type") or "").lower()
    text = decode_page(body)
    saved = []
    if "json" in ctype or text.lstrip()[:1] in ("{", "["):
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if data is not None:
            (out / "page.json").write_text(text, encoding="utf-8")
            saved.append("page.json")
            text = json_to_html(data)
    name = "posting-raw.html" if ("<" in text and ">" in text) else "posting-raw.txt"
    (out / name).write_text(text, encoding="utf-8")
    saved.append(name)
    meta = {"url": args.url, "final_url": final_url, "http_status": status, "content_type": ctype,
            "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
            "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    (out / "fetch.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"fetch_page: HTTP {status}, {len(body)} bytes, saved {', '.join(saved)} and fetch.json in {out}")
    if status >= 400:
        print("  The server answered with an error page. If the posting is not in the file, open it yourself and paste the text.")
    print(f"  next: python tools/job_check.py --in \"{out / name}\" --country <CC> "
          f"--profile my/profile/profile.en.json --save \"{out}\"")
    return 0


if __name__ == "__main__":
    sys.exit(main())
