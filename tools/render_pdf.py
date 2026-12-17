#!/usr/bin/env python3
"""Print a local HTML file to PDF with headless Microsoft Edge or Google Chrome.

Why a browser: it shapes Arabic and lays out right-to-left text correctly and
it writes a real text layer, so an ATS (and pypdf) can read the PDF. No LaTeX,
no extra packages.

Privacy: the page is opened from disk with a fresh, empty browser profile that
is deleted afterwards, background networking, sync, extensions and component
updates are switched off, and the templates in this repo load nothing from the
internet.

Usage:
  python tools/render_pdf.py INPUT.html OUTPUT.pdf
  python tools/render_pdf.py --find-browser
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WINDOWS_CANDIDATES = [
    r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
    r"%LocalAppData%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
    r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
    r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
]
MAC_CANDIDATES = [
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]
LINUX_NAMES = ["microsoft-edge", "microsoft-edge-stable", "google-chrome", "google-chrome-stable",
               "chromium", "chromium-browser"]


def find_browser() -> str | None:
    """Return the path of an installed Edge or Chrome, or None."""
    override = os.environ.get("AJS_BROWSER")
    if override and Path(override).is_file():
        return override
    if os.name == "nt":
        for raw in WINDOWS_CANDIDATES:
            path = Path(os.path.expandvars(raw))
            if path.is_file():
                return str(path)
    elif sys.platform == "darwin":
        for raw in MAC_CANDIDATES:
            if Path(raw).is_file():
                return raw
    for name in LINUX_NAMES + ["msedge", "chrome"]:
        found = shutil.which(name)
        if found:
            return found
    return None


def render(html_path: Path, pdf_path: Path, timeout: int = 120) -> Path:
    """Render html_path to pdf_path. Raises RuntimeError with a readable message."""
    browser = find_browser()
    if not browser:
        raise RuntimeError(
            "No Microsoft Edge or Google Chrome found. Edge ships with Windows 10 and 11; "
            "install Edge or Chrome, or set AJS_BROWSER to the browser's full path.")
    html_path = html_path.resolve()
    if not html_path.is_file():
        raise RuntimeError(f"HTML file not found: {html_path}")
    pdf_path = pdf_path.resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    if pdf_path.exists():
        pdf_path.unlink()
    # A fresh profile for every render: reusing one makes the second render
    # silently produce no file on Windows.
    profile = Path(tempfile.mkdtemp(prefix="ajs-browser-"))
    cmd = [
        browser,
        "--headless",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-sync",
        "--disable-background-networking",
        "--disable-component-update",
        "--disable-default-apps",
        "--disable-features=Translate,OptimizationHints,MediaRouter",
        "--no-pdf-header-footer",
        "--print-to-pdf-no-header",
        f"--user-data-dir={profile}",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        # The browser can return before the file is flushed; wait briefly.
        for _ in range(50):
            if pdf_path.exists() and pdf_path.stat().st_size > 0:
                break
            time.sleep(0.2)
        if not pdf_path.exists() or pdf_path.stat().st_size == 0:
            tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-5:]
            raise RuntimeError("The browser did not write the PDF. " + " | ".join(tail))
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"The browser took longer than {timeout} seconds.") from exc
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    return pdf_path


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description="Print a local HTML file to PDF with headless Edge or Chrome.")
    parser.add_argument("html", nargs="?", type=Path)
    parser.add_argument("pdf", nargs="?", type=Path)
    parser.add_argument("--find-browser", action="store_true", help="print the browser path and exit")
    args = parser.parse_args(argv)
    if args.find_browser:
        found = find_browser()
        print(found or "NOT FOUND")
        return 0 if found else 1
    if not args.html or not args.pdf:
        parser.error("give INPUT.html and OUTPUT.pdf")
    try:
        out = render(args.html, args.pdf)
    except RuntimeError as exc:
        print(f"render_pdf: FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"render_pdf: OK {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
