"""Shared helpers for the arab-job-search tools (standard library only)."""

from __future__ import annotations

import html
import re
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
PRIVATE = ROOT / "my"  # everything personal lives here; .gitignore keeps it out of git

PRIVATE_DIRS = ["profile", "profile/source", "cv", "linkedin", "jobs", "interviews", "offers", "contracts"]


def utf8_console() -> None:
    """Make print() safe for Arabic on the Windows console."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def ensure_private_dirs() -> Path:
    for sub in PRIVATE_DIRS:
        (PRIVATE / sub).mkdir(parents=True, exist_ok=True)
    return PRIVATE


def load_json(path: Path) -> dict:
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"JSON error in {path}: line {exc.lineno}, column {exc.colno}: {exc.msg}")
    except FileNotFoundError:
        raise SystemExit(f"File not found: {path}")


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def lang_of(doc: dict) -> str:
    lang = ((doc.get("meta") or {}).get("language") or "en").lower()
    return "ar" if lang.startswith("ar") else "en"


MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_EN_LONG = ["January", "February", "March", "April", "May", "June", "July", "August",
                  "September", "October", "November", "December"]


def fmt_month(value: str | None, lang: str) -> str:
    """'2022-03' -> 'Mar 2022' (en) or '03/2022' (ar). Year-only stays a year."""
    if not value:
        return ""
    parts = str(value).strip().split("-")
    year = parts[0]
    if len(parts) >= 2 and parts[1].isdigit() and 1 <= int(parts[1]) <= 12:
        month = int(parts[1])
        return f"{MONTHS_EN[month - 1]} {year}" if lang == "en" else f"{month:02d}/{year}"
    return year


def fmt_range(start: str | None, end: str | None, lang: str) -> str:
    s, e = fmt_month(start, lang), fmt_month(end, lang)
    if lang == "en":
        if s and e:
            return f"{s} to {e}"
        if s:
            return f"{s} to Present"
        return e
    if s and e:
        return f"{s} إلى {e}"
    if s:
        return f"{s} حتى الآن"
    return e


def fmt_date_long(value: str, lang: str) -> str:
    """'2026-12-16' -> '16 December 2026' (en) or '16/12/2026' (ar)."""
    try:
        y, m, d = (int(x) for x in value.split("-"))
    except ValueError:
        return value
    if lang == "en":
        return f"{d} {MONTHS_EN_LONG[m - 1]} {y}"
    return f"{d:02d}/{m:02d}/{y}"


# "الله" and "لله" at the end of a word ("عبدالله"): many fonts draw them as one joined glyph.
ALLAH_WORD = re.compile("\u0644\u0644\u0647(?![\u0621-\u0652])")


def page_html(lang: str, title: str, body: str, css_file: str, theme: str | None = None) -> str:
    direction = "rtl" if lang == "ar" else "ltr"
    css = (TEMPLATES / css_file).read_text(encoding="utf-8")
    theme_attr = f' data-theme="{esc(theme)}"' if theme else ""
    # Chrome's PDF reader copies a glyph that holds several letters backwards, so such a page draws
    # "الله" letter by letter. The whole page, not only the word: a separate run would change the word order.
    body_attr = ' class="letters"' if lang == "ar" and ALLAH_WORD.search(body) else ""
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{lang}" dir="{direction}"{theme_attr}>\n<head>\n<meta charset="utf-8">\n'
        f"<title>{esc(title)}</title>\n<style>\n{css}\n</style>\n</head>\n"
        f"<body{body_attr}>\n{body}\n</body>\n</html>\n"
    )


def ltr(text) -> str:
    """Keep e-mails, phone numbers and links left-to-right inside Arabic text."""
    return f'<span dir="ltr">{esc(text)}</span>'


# A run of Latin words inside Arabic text ("Sample Fintech Ltd.", "Power BI"). Entities from esc() count as
# part of a word. A dot ends the run unless it belongs to an abbreviation such as "Ltd." or an initial.
_LATIN_WORD = r"[A-Za-z](?:[A-Za-z0-9+#_/@'-]|&amp;|&#x27;|\.(?=[A-Za-z0-9]))*"
_NUMBER = r"\d+(?:[.,]\d+)*"
# Words join with a space, " & " or ": " ("Microsoft Certified: Power BI"); a number may follow ("IELTS 7.5").
# A Latin note in brackets stays in the run ("Python (pandas)"); without it, an Arabic page shows "(pandas) Python".
_PART = "(?:" + _LATIN_WORD + "|" + _NUMBER + ")"
_BRACKETS = r" ?\(" + _PART + r"(?:(?: |, |: )" + _PART + r")*\)"
LATIN_RUN = re.compile(_LATIN_WORD + r"(?:(?: |: | &amp; )" + _PART + "|" + _BRACKETS + ")*")
ABBREVIATIONS = {"ltd", "co", "inc", "corp", "llc", "plc", "bros", "jr", "sr", "st", "dr", "mr", "ms", "no", "intl"}


def isolate_latin(body: str) -> str:
    """Wrap each Latin run of an Arabic page in <bdi>, so names keep their dots and lists keep their order.

    Without it, "Sample Fintech Ltd." shows as ".Sample Fintech Ltd" and "SQL، Python، Excel" reads backwards.
    Only text between tags is changed; e-mails and links already sit in dir="ltr" spans.
    """
    def wrap_run(m):
        run, end = m.group(0), m.end()
        text = m.string
        last = run.rsplit(" ", 1)[-1].lower()
        if end < len(text) and text[end] == "." and (last in ABBREVIATIONS or len(last) == 1):
            run += "."
        return f"<bdi>{run}</bdi>", len(run)

    def fix_text(node: str) -> str:
        out, pos = [], 0
        while True:
            m = LATIN_RUN.search(node, pos)
            if not m:
                out.append(node[pos:])
                return "".join(out)
            out.append(node[pos:m.start()])
            wrapped, used = wrap_run(m)
            out.append(wrapped)
            pos = m.start() + used

    parts = re.split(r"(<[^>]+>)", body)
    in_ltr = 0
    for i, part in enumerate(parts):
        if part.startswith("<"):
            if part.startswith('<span dir="ltr"'):
                in_ltr += 1
            elif part == "</span>" and in_ltr:
                in_ltr -= 1
            continue
        if part and not in_ltr:
            parts[i] = fix_text(part)
    return "".join(parts)
