#!/usr/bin/env python3
"""Build a cover letter PDF (English or Arabic) from a small JSON file.

Letter JSON fields:
  {
    "language": "en" | "ar",
    "profile": "my/profile/profile.en.json",   (sender name and contacts come from here)
    "date": "2026-12-16",
    "recipient": ["Hiring Team", "Company name", "City, Country"],
    "subject": "Application for Data Analyst (ref. 1234)",
    "greeting": "Dear Hiring Team,",
    "body": ["paragraph 1", "paragraph 2", "paragraph 3"],
    "closing": "Kind regards,"
  }
A relative "profile" path is read from the repository root.

Usage:
  python tools/build_letter.py my/jobs/<job>/letter.en.json --out my/jobs/<job>/letter-en.pdf
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, esc, fmt_date_long, isolate_latin, load_json, ltr, page_html, utf8_console  # noqa: E402

DASHES = re.compile("[\\u2013\\u2014\\u2012\\u2015]")
ARABIC_INDIC = re.compile("[\\u0660-\\u0669\\u06F0-\\u06F9]")
DIACRITICS = re.compile("[\\u064B-\\u0652\\u0670\\u0640]")
SEP = ' <span class="sep">|</span> '


def validate(letter: dict) -> list[str]:
    problems = []
    if letter.get("language") not in ("en", "ar"):
        problems.append('"language" must be "en" or "ar".')
    if not letter.get("body"):
        problems.append('"body" needs at least one paragraph.')
    words = sum(len(str(p).split()) for p in letter.get("body") or [])
    if words > 400:
        problems.append(f"The body has {words} words. Keep a cover letter under 400 words (aim for about 250).")
    for key in ("subject", "greeting", "closing"):
        if not str(letter.get(key) or "").strip():
            problems.append(f'"{key}" is empty.')
    texts = [str(letter.get(k) or "") for k in ("subject", "greeting", "closing")]
    texts += [str(x) for x in (letter.get("body") or []) + (letter.get("recipient") or [])]
    for text in texts:
        if DASHES.search(text):
            problems.append(f"Em or en dash in: {text[:60]}")
        if ARABIC_INDIC.search(text):
            problems.append(f"Arabic-Indic digits in: {text[:60]}. Use 0-9.")
        if "[" in text and "]" in text:
            problems.append(f"Placeholder left in the text: {text[:60]}")
    return problems


def undiacritize(value):
    """Remove Arabic diacritics from every string (they break ATS text extraction)."""
    if isinstance(value, str):
        return DIACRITICS.sub("", value)
    if isinstance(value, list):
        return [undiacritize(v) for v in value]
    if isinstance(value, dict):
        return {k: undiacritize(v) for k, v in value.items()}
    return value


def render_body(letter: dict, profile: dict) -> str:
    lang = letter["language"]
    basics = profile.get("basics") or {}
    contacts = [ltr(x) for x in (basics.get("email"), basics.get("phone")) if x]
    loc = basics.get("location") or {}
    comma = "، " if lang == "ar" else ", "
    place = comma.join(x for x in (loc.get("city"), loc.get("country")) if x)
    if place:
        contacts.insert(0, esc(place))
    out = ['<div class="sender">', f'<p class="name">{esc(basics.get("name"))}</p>']
    if contacts:
        out.append(f'<p class="contact">{SEP.join(contacts)}</p>')
    out.append("</div>")
    if letter.get("date"):
        out.append(f'<p class="date">{esc(fmt_date_long(letter["date"], lang))}</p>')
    rec = [r for r in letter.get("recipient") or [] if str(r).strip()]
    if rec:
        out.append('<div class="recipient">' + "".join(f"<p>{esc(r)}</p>" for r in rec) + "</div>")
    out.append(f'<p class="subject">{esc(letter["subject"])}</p>')
    out.append('<div class="body">')
    out.append(f"<p>{esc(letter['greeting'])}</p>")
    out.extend(f"<p>{esc(p)}</p>" for p in letter["body"])
    out.append("</div>")
    out.append(f'<div class="closing"><p>{esc(letter["closing"])}</p><p>{esc(basics.get("name"))}</p></div>')
    return "\n".join(out)


def build(letter_path: Path, out_pdf: Path) -> int:
    letter = load_json(letter_path)
    problems = validate(letter)
    profile_ref = letter.get("profile")
    profile = {}
    if profile_ref:
        ppath = Path(profile_ref)
        if not ppath.is_absolute():
            ppath = ROOT / ppath
        profile = load_json(ppath)
    if not (profile.get("basics") or {}).get("name"):
        problems.append('"profile" must point to a profile JSON with basics.name.')
    if problems:
        print("build_letter: FAILED, fix the letter first:")
        for p in problems:
            print("  - " + p)
        return 1
    lang = letter["language"]
    if lang == "ar":
        letter, profile = undiacritize(letter), undiacritize(profile)
    out_pdf = out_pdf.resolve()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    html_path = out_pdf.with_suffix(".html")
    body = render_body(letter, profile)
    if lang == "ar":
        body = isolate_latin(body)
    words = sum(len(str(p).split()) for p in letter["body"])
    if words < 120:
        print(f"build_letter: note: the body has only {words} words; most letters need 150 to 350.")
    html_path.write_text(page_html(lang, letter["subject"], body, "letter.css"), encoding="utf-8")
    from render_pdf import render
    from pdf_text_fix import fix_pdf
    from check_pdf import check
    try:
        render(html_path, out_pdf)
    except RuntimeError as exc:
        print(f"build_letter: FAILED to print the PDF: {exc}")
        return 1
    fix_pdf(out_pdf)
    print(f"build_letter: PDF written {out_pdf}")
    expect = [w for p in letter["body"] for w in re.findall(r"\w+", p) if len(w) > 3][:40]
    ok, lines = check(out_pdf, None, max_pages=1, expect=[" ".join(expect)], lang=lang)
    print(f"check_pdf: {'PASS' if ok else 'FAIL'}")
    for line in lines:
        print("  - " + line)
    return 0 if ok else 1


def main(argv=None) -> int:
    utf8_console()
    parser = argparse.ArgumentParser(description="Build a cover letter PDF from a letter JSON.")
    parser.add_argument("letter", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    return build(args.letter, args.out)


if __name__ == "__main__":
    sys.exit(main())
