#!/usr/bin/env python3
"""Scan this folder before you share it or push a fork.

Fails when it finds:
  * personal data where it should not be: real-looking e-mails or phone numbers
    in tracked files, files inside my/ that git would commit, CV or offer PDFs
    outside examples/;
  * hidden Unicode (zero-width, direction overrides, tag characters) in any
    text file, which can hide instructions from a human reader.
Reports (does not fail) em or en dashes in Markdown, for the writing style.

tools/posting_guard.py is skipped for hidden Unicode on purpose: it lists those
characters in its detection tables.

Usage:  python tools/scan_repo.py [--strict-style]
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, utf8_console  # noqa: E402

TEXT_EXT = {".md", ".py", ".json", ".txt", ".html", ".css", ".csv", ".toml", ".yml", ".yaml", ".gitignore", ""}
SKIP_DIRS = {".git", "my", "__pycache__", ".claude/worktrees"}
HIDDEN_OK = {"tools/posting_guard.py"}
EMAIL = re.compile(r"[\w.+-]+@([\w-]+\.)+[A-Za-z]{2,}")
EMAIL_OK = re.compile(r"@(example\.(com|org|net)|users\.noreply\.github\.com|anthropic\.com)$", re.I)
PHONE = re.compile(r"(?<![\w/=.-])\+\d{1,3}[ ]?\d{1,4}[ ]?\d{3,4}[ ]?\d{3,4}(?![\w/])")
DASH = re.compile("[\\u2013\\u2014]")


def hidden_chars(line: str) -> list[str]:
    found = []
    for ch in line:
        cp = ord(ch)
        if unicodedata.category(ch) == "Cf" or 0xE0000 <= cp <= 0xE007F or cp in (0x00AD, 0x3164, 0x115F, 0x1160):
            found.append(f"U+{cp:04X}")
    return found


def files_to_scan() -> list[Path]:
    out = []
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT).as_posix()
        if not path.is_file() or any(rel == d or rel.startswith(d + "/") for d in SKIP_DIRS):
            continue
        out.append(path)
    return sorted(out)


def git_tracked_private() -> list[str]:
    try:
        res = subprocess.run(["git", "status", "--porcelain", "--ignored=no", "--untracked-files=all"],
                             cwd=ROOT, capture_output=True, text=True, timeout=30)
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return []
    if res.returncode != 0:
        return []
    names = [l[3:].strip().strip('"') for l in res.stdout.splitlines()] + tracked.stdout.splitlines()
    return sorted({n for n in names if n == "my" or n.startswith("my/")})


def main(argv=None) -> int:
    utf8_console()
    parser = argparse.ArgumentParser(description="Privacy and hidden-Unicode scan before sharing.")
    parser.add_argument("--strict-style", action="store_true", help="also fail on em or en dashes in Markdown")
    args = parser.parse_args(argv)
    problems, style = [], []
    for path in files_to_scan():
        rel = path.relative_to(ROOT).as_posix()
        if path.suffix.lower() == ".pdf" and not rel.startswith("examples/"):
            problems.append(f"{rel}: a PDF outside examples/. CVs, offers and contracts belong in my/.")
            continue
        if path.suffix.lower() not in TEXT_EXT and path.name not in ("LICENSE",):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            problems.append(f"{rel}: not UTF-8 text")
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if rel not in HIDDEN_OK:
                hc = hidden_chars(line)
                if hc and not (n == 1 and line.startswith("\uFEFF") and len(hc) == 1):
                    problems.append(f"{rel}:{n}: hidden characters {', '.join(sorted(set(hc)))}")
            for m in EMAIL.finditer(line):
                if not EMAIL_OK.search(m.group(0)):
                    problems.append(f"{rel}:{n}: e-mail address {m.group(0)} (use name@example.com in shared files)")
            for m in PHONE.finditer(line):
                if not re.fullmatch(r"\+0+[ 0]*", m.group(0)):
                    problems.append(f"{rel}:{n}: phone number {m.group(0)}")
            if path.suffix.lower() == ".md" and DASH.search(line):
                style.append(f"{rel}:{n}: em or en dash")
    for name in git_tracked_private():
        problems.append(f"{name}: inside my/ but git would commit it. Check .gitignore.")
    if not (ROOT / ".gitignore").is_file() or "my/" not in (ROOT / ".gitignore").read_text(encoding="utf-8"):
        problems.append(".gitignore is missing or does not list my/")
    for p in problems:
        print("FAIL  " + p)
    for s in style:
        print("STYLE " + s)
    if args.strict_style:
        problems += style
    print(f"scan_repo: {'FAIL' if problems else 'PASS'} ({len(problems)} problem(s), {len(style)} style note(s))")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
