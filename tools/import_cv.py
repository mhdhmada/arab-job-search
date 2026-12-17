#!/usr/bin/env python3
"""Read the text out of your existing CV or LinkedIn profile PDF so Claude can build your profile.

Supports .pdf (pypdf), .docx (Word, read with the standard library) and .txt / .md.
The text is saved in my/profile/source/ (private, ignored by git). Hidden
characters are removed and counted, and Arabic presentation forms are turned
back into normal letters.

LinkedIn: open your own profile, choose More (or Resources), then "Save to PDF",
and pass that file here. This tool never logs in to LinkedIn or downloads anything.

Usage:
  python tools/import_cv.py "C:/Users/you/Downloads/Profile.pdf"
  python tools/import_cv.py my_cv.docx --out my/profile/source/cv.txt
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PRIVATE, ensure_private_dirs, utf8_console  # noqa: E402

INVISIBLE = re.compile("[\\u200B-\\u200F\\u202A-\\u202E\\u2060-\\u2069\\uFEFF\\u00AD\\U000E0000-\\U000E007F]")
PRESENTATION = re.compile("[\\uFB00-\\uFB06\\uFB50-\\uFDFF\\uFE70-\\uFEFF]")  # incl. Latin ligatures
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        raise SystemExit("pypdf is missing. Run: python -m pip install pypdf")
    reader = PdfReader(str(path))
    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception:
            raise SystemExit("This PDF is password-protected. Save an unprotected copy first.")
    return "\n\n".join(page.extract_text() or "" for page in reader.pages)


def read_docx(path: Path) -> str:
    try:
        with zipfile.ZipFile(path) as zf:
            xml = zf.read("word/document.xml")
    except (zipfile.BadZipFile, KeyError):
        raise SystemExit("This does not look like a Word .docx file. Save it as .docx or PDF and try again.")
    root = ElementTree.fromstring(xml)
    paragraphs = []
    for para in root.iter(f"{W_NS}p"):
        parts = []
        for node in para.iter():
            if node.tag == f"{W_NS}t" and node.text:
                parts.append(node.text)
            elif node.tag == f"{W_NS}tab":
                parts.append("\t")
            elif node.tag == f"{W_NS}br":
                parts.append("\n")
        paragraphs.append("".join(parts))
    return "\n".join(paragraphs)


def clean(text: str) -> tuple[str, int]:
    hidden = len(INVISIBLE.findall(text))
    text = INVISIBLE.sub("", text)
    text = PRESENTATION.sub(lambda m: unicodedata.normalize("NFKC", m.group(0)), text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n", hidden


def main(argv=None) -> int:
    utf8_console()
    parser = argparse.ArgumentParser(description="Extract text from a CV or LinkedIn PDF, DOCX or TXT.")
    parser.add_argument("file", type=Path)
    parser.add_argument("--out", type=Path, help="where to save the text (default my/profile/source/<name>.txt)")
    args = parser.parse_args(argv)
    src = args.file
    if not src.is_file():
        print(f"import_cv: file not found: {src}")
        return 1
    ext = src.suffix.lower()
    if ext == ".pdf":
        text = read_pdf(src)
    elif ext == ".docx":
        text = read_docx(src)
    elif ext in (".txt", ".md"):
        text = src.read_text(encoding="utf-8", errors="replace")
    elif ext == ".doc":
        print("import_cv: old .doc files are not supported. Open it in Word and save as .docx or PDF.")
        return 1
    else:
        print(f"import_cv: unsupported file type {ext}. Use PDF, DOCX or TXT.")
        return 1
    text, hidden = clean(text)
    if len(text.strip()) < 100:
        print("import_cv: almost no text found. If this is a scanned image, an ATS cannot read it either:")
        print("  type your CV details in /profile instead (interview mode).")
        return 1
    if args.out is None:
        ensure_private_dirs()
    out = args.out or (PRIVATE / "profile" / "source" / (re.sub(r"[^\w.-]+", "_", src.stem) + ".txt"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    words = len(text.split())
    print(f"import_cv: OK, {words} words saved to {out}")
    if hidden:
        print(f"import_cv: removed {hidden} hidden characters (zero-width or direction marks).")
    if re.search("[\\u0600-\\u06FF]", text) and re.search("[A-Za-z]", text):
        print("import_cv: mixed Arabic and English text. Word order of mixed lines may be off in the extract;")
        print("  check names, dates and numbers against the original file.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
