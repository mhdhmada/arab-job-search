#!/usr/bin/env python3
"""ATS text check for a CV or cover letter PDF (uses pypdf only).

What it checks:
  * the PDF has a real text layer (not a scanned image) and every font is embedded;
  * page count is within the limit;
  * the words an ATS must find are in the extracted text (name, e-mail, job
    titles, employers, schools ...), read from the profile JSON when given;
  * no Arabic presentation forms, no Arabic-Indic digits, no em or en dashes,
    no invisible characters in the text layer;
  * section headings come out in reading order (English, single column).

Usage:
  python tools/check_pdf.py FILE.pdf [--profile PROFILE.json] [--max-pages 2]
                            [--expect WORD ...] [--dump]
Exit code 0 = PASS, 1 = FAIL (the reasons are printed).
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import lang_of, load_json, utf8_console  # noqa: E402

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover
    sys.exit("pypdf is missing. Run: python -m pip install pypdf")

from pdf_text_fix import count_arabic_labels  # noqa: E402

PRESENTATION = re.compile("[\uFB50-\uFDFF\uFE70-\uFEFF]")
LIGATURES = re.compile("[\uFB00-\uFB06]")
ARABIC_INDIC = re.compile("[\u0660-\u0669\u06F0-\u06F9]")
DASHES = re.compile("[\u2013\u2014\u2012\u2015]")
DIACRITICS = re.compile("[\u064B-\u0652\u0670\u0640]")
WORD = re.compile(r"[\w@+'/-]+", re.U)

HEADINGS = {
    "en": ["Professional Summary", "Experience", "Education", "Skills", "Languages",
           "Certifications", "Projects", "Volunteering", "Awards", "Personal Details"],
    "ar": ["الملخص المهني", "الخبرة العملية", "التعليم", "المهارات", "اللغات",
           "الشهادات المهنية", "المشاريع", "العمل التطوعي", "الجوائز", "بيانات شخصية"],
}


def extract(pdf: Path) -> tuple[str, int, list[str], list[str]]:
    """(text, pages, fonts not embedded, Type3 fonts)."""
    reader = PdfReader(str(pdf))
    pages = [page.extract_text() or "" for page in reader.pages]
    not_embedded, type3 = [], []
    for page in reader.pages:
        res = page.get("/Resources")
        if res is None:
            continue
        fonts = res.get_object().get("/Font")
        if fonts is None:
            continue
        for ref in fonts.get_object().values():
            font = ref.get_object()
            name = str(font.get("/BaseFont"))
            desc = None
            if font.get("/Subtype") == "/Type0":
                kids = font.get("/DescendantFonts")
                if kids:
                    desc = kids.get_object()[0].get_object().get("/FontDescriptor")
            else:
                desc = font.get("/FontDescriptor")
            if font.get("/Subtype") == "/Type3":
                type3.append(name)
                continue
            if desc is None:
                not_embedded.append(name)
                continue
            desc = desc.get_object()
            if not any(k in desc for k in ("/FontFile", "/FontFile2", "/FontFile3")):
                not_embedded.append(name)
    return "\n".join(pages), len(reader.pages), sorted(set(not_embedded)), sorted(set(type3))


SKIP_KEYS = {"startDate", "endDate", "date", "releaseDate", "countryCode", "url", "image", "network", "username"}


def _strings(node):
    """Every printed string; dates and codes are skipped because the CV prints them in another format."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key not in SKIP_KEYS:
                yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif isinstance(node, str):
        yield node


def tokens_from_profile(doc: dict) -> tuple[list[str], list[str]]:
    """(exact strings, words) the text layer must contain: every word the CV prints."""
    basics = doc.get("basics") or {}
    exact = [x for x in (basics.get("email"),) if x]
    printed = {k: v for k, v in doc.items() if k not in ("meta", "custom")}
    printed["cvDetails"] = (doc.get("custom") or {}).get("cvDetails") or []
    words = []
    for text in _strings(printed):
        if text.startswith(("http://", "https://")):
            continue
        text = DIACRITICS.sub("", text)
        words += [w for w in WORD.findall(text) if len(w) > 1]
    return exact, words


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


def check(pdf: Path, profile: dict | None = None, max_pages: int = 2,
          expect: list[str] | None = None, lang: str | None = None) -> tuple[bool, list[str]]:
    problems, notes = [], []
    text, n_pages, not_embedded, type3 = extract(pdf)
    lang = lang or (lang_of(profile) if profile else ("ar" if re.search("[\u0600-ۿ]", text) else "en"))
    if len(text.strip()) < 200:
        problems.append(f"Almost no text in the PDF ({len(text.strip())} characters). An ATS reads nothing from an image.")
    if n_pages > max_pages:
        problems.append(f"{n_pages} pages; the limit is {max_pages}. Shorten the content.")
    if not_embedded:
        problems.append("Fonts not embedded: " + ", ".join(not_embedded))
    if type3:
        problems.append(f"{len(type3)} Type3 font(s): the letters are drawn shapes that an ATS may not read. "
                        "Use a static font such as Segoe UI or Calibri, not a variable font.")
    if PRESENTATION.search(text):
        problems.append(f"{len(PRESENTATION.findall(text))} Arabic presentation-form characters in the text layer. "
                        "Run tools/pdf_text_fix.py on the PDF.")
    if LIGATURES.search(text):
        problems.append(f"{len(LIGATURES.findall(text))} Latin ligature characters (such as the joined 'fi') in the text layer: "
                        "an ATS may not match words like 'certified'. Rebuild with the current templates.")
    if ARABIC_INDIC.search(text):
        problems.append("Arabic-Indic digits found. Use Western digits 0-9 in CVs (ATS read them reliably).")
    if DASHES.search(text):
        problems.append("Em or en dash found in the text. Write 'to' (or 'إلى') for ranges and commas for pauses.")
    invisible = [c for c in text if unicodedata.category(c) == "Cf"]
    if invisible:
        names = sorted({f"U+{ord(c):04X}" for c in invisible})
        problems.append("Invisible characters in the text layer: " + ", ".join(names))

    flat = normalize(text)
    flat_words = set(WORD.findall(flat))
    exact, words = tokens_from_profile(profile) if profile else ([], [])
    for item in (expect or []):
        if " " in item:
            words += WORD.findall(item)
        else:
            exact.append(item)
    for item in exact:
        if item not in flat:
            problems.append(f"Not found in the PDF text: {item}")
    if words:
        missing = [w for w in words if w not in flat_words and w not in flat]
        share = 1 - len(missing) / len(words)
        if missing and share < 0.97:
            problems.append(f"Only {share:.0%} of the key words were found. Missing: " + ", ".join(sorted(set(missing))[:20]))
        elif missing:
            notes.append("Minor: not found as separate words: " + ", ".join(sorted(set(missing))))
        notes.append(f"Key words found: {len(words) - len(missing)}/{len(words)}")

    if lang == "ar":
        labels = count_arabic_labels(pdf)
        if labels:
            notes.append(f"{labels} Arabic letter group(s) may be copied backwards from Chrome's PDF viewer. "
                         "Run tools/pdf_text_fix.py on the PDF, or use Segoe UI.")
    if lang in HEADINGS:
        positions = [(flat.find(h), h) for h in HEADINGS[lang] if flat.find(h) >= 0]
        if positions != sorted(positions):
            problems.append("Section headings are out of order in the text layer (multi-column layout?).")
        if positions:
            notes.append("Sections found: " + ", ".join(h for _, h in positions))
    notes.insert(0, f"Pages: {n_pages}, characters: {len(text)}, language: {lang}")
    return (not problems), problems + notes if problems else notes


def main(argv=None) -> int:
    utf8_console()
    parser = argparse.ArgumentParser(description="ATS text check for a CV or letter PDF.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--profile", type=Path, help="profile JSON used to build the CV")
    parser.add_argument("--max-pages", type=int, default=2)
    parser.add_argument("--expect", nargs="*", default=[], help="extra words or phrases that must appear")
    parser.add_argument("--lang", choices=["en", "ar"])
    parser.add_argument("--dump", action="store_true", help="print the extracted text")
    args = parser.parse_args(argv)
    if not args.pdf.is_file():
        print(f"check_pdf: file not found: {args.pdf}")
        return 1
    profile = load_json(args.profile) if args.profile else None
    ok, lines = check(args.pdf, profile, args.max_pages, args.expect, args.lang)
    print(f"check_pdf: {'PASS' if ok else 'FAIL'} {args.pdf.name}")
    for line in lines:
        print("  - " + line)
    if args.dump:
        print("--- extracted text ---")
        print(extract(args.pdf)[0])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
