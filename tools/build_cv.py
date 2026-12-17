#!/usr/bin/env python3
"""Build a CV PDF (English or Arabic) from a profile JSON file.

The profile uses JSON Resume field names (https://jsonresume.org, MIT) plus a
`custom` block for details such as work authorization. `meta.language` decides
the language and direction: "en" (left-to-right) or "ar" (right-to-left).

Steps: check the profile, write HTML, print it to PDF with Edge or Chrome,
normalize the Arabic text layer, then run the ATS text check.

Two styles:
  ats       (default) one column, plain, for online portals and ATS systems.
  designed  side column, initials or photo, number cards, skill chips, for a person
            (an e-mail, a LinkedIn message, an interview). Themes: emerald, plum, graphite.

Usage:
  python tools/build_cv.py my/profile/profile.en.json --out my/cv/cv-en.pdf
  python tools/build_cv.py my/profile/profile.ar.json --out my/cv/cv-ar.pdf
  python tools/build_cv.py my/profile/profile.ar.json --out my/cv/cv-designed-ar.pdf --style designed --theme plum
Options: --max-pages N (default 2), --html-only (skip the PDF), --master PROFILE (tailored CVs)
Nothing in `custom` is printed except `custom.cvDetails` and, in the designed style, `custom.cvStats`
(up to 4 number cards; every number in them must already be in the summary or the highlights).
The designed style shows `basics.image` only if it is a local JPG or PNG inside the private my/ folder.
"""

from __future__ import annotations

import argparse
import base64
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PRIVATE, ROOT, esc, fmt_month, isolate_latin, fmt_range, lang_of, load_json, ltr, page_html, utf8_console  # noqa: E402
from cv_designed import THEMES, render_designed  # noqa: E402

LABELS = {
    "en": {"summary": "Professional Summary", "work": "Experience", "education": "Education",
           "skills": "Skills", "languages": "Languages", "certificates": "Certifications",
           "projects": "Projects", "volunteer": "Volunteering", "awards": "Awards",
           "details": "Personal Details", "in": "in", "comma": ", "},
    "ar": {"summary": "الملخص المهني", "work": "الخبرة العملية", "education": "التعليم",
           "skills": "المهارات", "languages": "اللغات", "certificates": "الشهادات المهنية",
           "projects": "المشاريع", "volunteer": "العمل التطوعي", "awards": "الجوائز",
           "details": "بيانات شخصية", "in": "في", "comma": "، "},
}

DASHES = re.compile("[\u2013\u2014\u2012\u2015]")
ARABIC_INDIC = re.compile("[\u0660-\u0669\u06F0-\u06F9]")
INVISIBLE = re.compile("[\u200B-\u200F\u202A-\u202E\u2060-\u2069\uFEFF\xAD]")
DATE_OK = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
SEP = ' <span class="sep">|</span> '
DIACRITICS = re.compile("[\u064B-\u0652\u0670\u0640]")  # tashkeel, superscript alef, tatweel


def walk_strings(node, path="$"):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk_strings(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from walk_strings(value, f"{path}[{i}]")
    elif isinstance(node, str):
        yield path, node


def validate(doc: dict) -> list[str]:
    """Problems that would make the CV wrong or unsafe. Empty list = OK."""
    problems = []
    lang = lang_of(doc)
    basics = doc.get("basics") or {}
    if not (basics.get("name") or "").strip():
        problems.append("basics.name is empty.")
    if not (basics.get("email") or basics.get("phone")):
        problems.append("Add at least an e-mail or a phone number in basics.")
    printed = {k: v for k, v in doc.items() if k != "custom"}
    printed["cvDetails"] = (doc.get("custom") or {}).get("cvDetails") or []
    printed["cvStats"] = (doc.get("custom") or {}).get("cvStats") or []
    for path, value in walk_strings(printed):
        if DASHES.search(value):
            problems.append(f"{path}: contains an em or en dash. Use 'to' / 'إلى' or a comma.")
        if ARABIC_INDIC.search(value):
            problems.append(f"{path}: contains Arabic-Indic digits. Use 0-9.")
        if INVISIBLE.search(value):
            problems.append(f"{path}: contains an invisible character.")
        if path.endswith(("startDate", "endDate", ".date", "releaseDate")) and value and not DATE_OK.match(value):
            problems.append(f"{path}: date '{value}' must be YYYY, YYYY-MM or YYYY-MM-DD.")
    if lang == "ar" and not re.search("[\u0600-ۿ]", basics.get("name", "") + basics.get("summary", "")):
        problems.append("meta.language is 'ar' but the name and summary have no Arabic text.")
    for i, job in enumerate(doc.get("work") or []):
        if not job.get("position") or not job.get("name"):
            problems.append(f"work[{i}] needs both 'position' and 'name' (employer).")
    problems += stats_problems(doc)
    return problems


def stats_problems(doc: dict) -> list[str]:
    """Number cards (custom.cvStats) may only repeat facts already in the summary or the highlights."""
    stats = (doc.get("custom") or {}).get("cvStats")
    if not stats:
        return []
    if not isinstance(stats, list) or len(stats) > 4:
        return ["custom.cvStats must be a list of at most 4 items: {\"value\": \"92%\", \"label\": \"...\"}."]
    basics = doc.get("basics") or {}
    sources = [basics.get("summary") or ""]
    for key in ("work", "projects", "volunteer"):
        for item in doc.get(key) or []:
            sources.append(item.get("summary") or "")
            sources += [str(h) for h in item.get("highlights") or []]
    text = "\n".join(sources)
    known = set(NUMBER.findall(text))
    problems = []
    for i, item in enumerate(stats):
        value, label = str((item or {}).get("value") or "").strip(), str((item or {}).get("label") or "").strip()
        if not value or not label:
            problems.append(f"custom.cvStats[{i}] needs both 'value' and 'label'.")
            continue
        numbers = NUMBER.findall(value + " " + label)
        for n in numbers:
            if n not in known:
                problems.append(f"custom.cvStats[{i}]: the number {n} is not in the summary or any highlight. "
                                "A number card may only repeat a fact that is already written there.")
        if not numbers and value.lower() not in text.lower():
            problems.append(f"custom.cvStats[{i}]: '{value}' is not in the summary or any highlight.")
    return problems


def contact_line(basics: dict, lang: str) -> str:
    parts = []
    loc = basics.get("location") or {}
    place = [loc.get("city"), loc.get("country") or loc.get("region")]
    place = LABELS[lang]["comma"].join(p for p in place if p)
    if place:
        parts.append(esc(place))
    if basics.get("email"):
        parts.append(ltr(basics["email"]))
    if basics.get("phone"):
        parts.append(ltr(basics["phone"]))
    links = [basics.get("url")] + [p.get("url") for p in basics.get("profiles") or []]
    for link in links:
        if link:
            parts.append(ltr(re.sub(r"^https?://(www\.)?", "", link).rstrip("/")))
    return f'<p class="contact">{SEP.join(parts)}</p>'


def label_line(label, value) -> str:
    # The empty span keeps the label and the value as separate text runs, so a PDF
    # reader does not glue the Arabic value to the bold label (tested with pypdf).
    return f'<p><span class="label">{esc(label)}:</span> <span></span>{esc(value)}</p>'


def strip_diacritics(node):
    """Remove Arabic tashkeel and tatweel: ATS text extraction breaks words around them."""
    if isinstance(node, dict):
        return {k: strip_diacritics(v) for k, v in node.items()}
    if isinstance(node, list):
        return [strip_diacritics(v) for v in node]
    if isinstance(node, str):
        return DIACRITICS.sub("", node)
    return node


def bullets(items) -> str:
    items = [i for i in (items or []) if str(i).strip()]
    if not items:
        return ""
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def section(key: str, lang: str, inner: str) -> str:
    if not inner.strip():
        return ""
    return f'<section class="{key}"><h2>{LABELS[lang][key]}</h2>{inner}</section>'


def render_body(doc: dict) -> str:
    lang = lang_of(doc)
    L = LABELS[lang]
    basics = doc.get("basics") or {}
    out = ["<header>", f"<h1>{esc(basics.get('name'))}</h1>"]
    if basics.get("label"):
        out.append(f'<p class="headline">{esc(basics["label"])}</p>')
    out.append(contact_line(basics, lang))
    out.append("</header>")

    if basics.get("summary"):
        out.append(section("summary", lang, f"<p>{esc(basics['summary'])}</p>"))

    work = []
    for job in doc.get("work") or []:
        title = f"{esc(job.get('position'))}{L['comma']}{esc(job.get('name'))}"
        meta = [x for x in (esc(job.get("location") or ""), esc(fmt_range(job.get("startDate"), job.get("endDate"), lang))) if x]
        block = [f'<div class="item"><p class="item-title">{title}</p>']
        if meta:
            block.append(f'<p class="item-meta">{SEP.join(meta)}</p>')
        if job.get("summary"):
            block.append(f"<p>{esc(job['summary'])}</p>")
        block.append(bullets(job.get("highlights")))
        block.append("</div>")
        work.append("".join(block))
    out.append(section("work", lang, "".join(work)))

    edu = []
    for e in doc.get("education") or []:
        degree = e.get("studyType") or ""
        if e.get("area"):
            degree = f"{degree} {L['in']} {e['area']}" if degree else e["area"]
        title = L["comma"].join(x for x in (degree, e.get("institution")) if x)
        meta = [x for x in (e.get("location"), fmt_range(e.get("startDate"), e.get("endDate"), lang) if e.get("startDate") else fmt_month(e.get("endDate"), lang), e.get("score")) if x]
        block = f'<div class="item"><p class="item-title">{esc(title)}</p>'
        if meta:
            block += f'<p class="item-meta">{SEP.join(esc(m) for m in meta)}</p>'
        block += bullets(e.get("courses")) + "</div>"
        edu.append(block)
    out.append(section("education", lang, "".join(edu)))

    skills = []
    for s in doc.get("skills") or []:
        kws = L["comma"].join(s.get("keywords") or [])
        if s.get("name") and kws:
            skills.append(label_line(s["name"], kws))
        elif s.get("name"):
            skills.append(f"<p>{esc(s['name'])}</p>")
    out.append(section("skills", lang, "".join(skills)))

    langs = [f"{l.get('language')} ({l.get('fluency')})" if l.get("fluency") else str(l.get("language"))
             for l in doc.get("languages") or [] if l.get("language")]
    if langs:
        out.append(section("languages", lang, f"<p>{esc(L['comma'].join(langs))}</p>"))

    certs = []
    for c in doc.get("certificates") or []:
        line = L["comma"].join(x for x in (c.get("name"), c.get("issuer"), fmt_month(c.get("date"), lang)) if x)
        certs.append(f"<li>{esc(line)}</li>")
    if certs:
        out.append(section("certificates", lang, "<ul>" + "".join(certs) + "</ul>"))

    projects = []
    for p in doc.get("projects") or []:
        block = f'<div class="item"><p class="item-title">{esc(p.get("name"))}</p>'
        rng = fmt_range(p.get("startDate"), p.get("endDate"), lang) if p.get("startDate") else ""
        meta = [x for x in (rng, p.get("url")) if x]
        if meta:
            block += f'<p class="item-meta">{SEP.join(ltr(m) if m == p.get("url") else esc(m) for m in meta)}</p>'
        desc = p.get("summary") or p.get("description")
        if desc:
            block += f"<p>{esc(desc)}</p>"
        block += bullets(p.get("highlights")) + "</div>"
        projects.append(block)
    out.append(section("projects", lang, "".join(projects)))

    vol = []
    for v in doc.get("volunteer") or []:
        title = L["comma"].join(x for x in (v.get("position"), v.get("organization")) if x)
        block = f'<div class="item"><p class="item-title">{esc(title)}</p>'
        rng = fmt_range(v.get("startDate"), v.get("endDate"), lang) if v.get("startDate") else ""
        if rng:
            block += f'<p class="item-meta">{esc(rng)}</p>'
        if v.get("summary"):
            block += f"<p>{esc(v['summary'])}</p>"
        block += bullets(v.get("highlights")) + "</div>"
        vol.append(block)
    out.append(section("volunteer", lang, "".join(vol)))

    awards = [f"<li>{esc(L['comma'].join(x for x in (a.get('title'), a.get('awarder'), fmt_month(a.get('date'), lang)) if x))}</li>"
              for a in doc.get("awards") or [] if a.get("title")]
    if awards:
        out.append(section("awards", lang, "<ul>" + "".join(awards) + "</ul>"))

    details = [d for d in ((doc.get("custom") or {}).get("cvDetails") or []) if d.get("label") and d.get("value")]
    if details:
        rows = "".join(label_line(d["label"], d["value"]) for d in details)
        out.append(section("details", lang, rows))
    return "\n".join(x for x in out if x)


NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
NOT_PRINTED = ("startDate", "endDate", "date", "releaseDate", "url", "countryCode", "image", "username", "network")


def printed_text(doc: dict) -> str:
    keep = {k: v for k, v in doc.items() if k not in ("custom", "meta")}
    keep["cvDetails"] = (doc.get("custom") or {}).get("cvDetails") or []
    keep["cvStats"] = (doc.get("custom") or {}).get("cvStats") or []
    return "\n".join(v for path, v in walk_strings(keep) if not path.endswith(NOT_PRINTED))


def fact_gate(doc: dict, master: dict) -> list[str]:
    """A tailored CV may reword and reorder, never add: every number, employer, title and date must be in the master."""
    problems = []
    master_numbers = set(NUMBER.findall(printed_text(master)))
    for n in sorted(set(NUMBER.findall(printed_text(doc))) - master_numbers):
        problems.append(f"The number {n} is not in the master profile. Remove it, or add the real fact to the master first.")
    jobs = {(j.get("name"), j.get("position")): (j.get("startDate"), j.get("endDate")) for j in master.get("work") or []}
    for j in doc.get("work") or []:
        key = (j.get("name"), j.get("position"))
        if key not in jobs:
            problems.append(f"work: '{key[1]}' at '{key[0]}' is not in the master profile with that exact title and employer.")
        elif jobs[key] != (j.get("startDate"), j.get("endDate")):
            problems.append(f"work: dates for '{key[0]}' differ from the master profile.")
    schools = {e.get("institution") for e in master.get("education") or []}
    for e in doc.get("education") or []:
        if e.get("institution") not in schools:
            problems.append(f"education: '{e.get('institution')}' is not in the master profile.")
    return problems


PHOTO_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


def photo_data_uri(value: str | None, private: Path = PRIVATE) -> tuple[str | None, str]:
    """(data URI, note). The photo must be a local image inside the private folder; it is embedded,
    so the PDF needs no file or network access. Anything else falls back to the initials."""
    if not value:
        return None, ""
    if re.match(r"^[a-z][a-z0-9+.-]*://", value, re.I):
        return None, "photo skipped: basics.image is a web link. Save the photo in my/profile/ and put its path there."
    path = Path(value)
    path = (path if path.is_absolute() else ROOT / path).resolve()
    if not path.is_relative_to(private.resolve()):
        return None, "photo skipped: basics.image must be inside the private my/ folder (for example my/profile/photo.jpg)."
    kind = PHOTO_TYPES.get(path.suffix.lower())
    if not kind:
        return None, "photo skipped: use a .jpg or .png file."
    if not path.is_file():
        return None, f"photo skipped: {value} was not found."
    data = path.read_bytes()
    if len(data) > 5 * 1024 * 1024:
        return None, "photo skipped: the file is larger than 5 MB. Use a smaller copy."
    return f"data:{kind};base64,{base64.b64encode(data).decode('ascii')}", "photo added from basics.image"


def build(profile_path: Path, out_pdf: Path, max_pages: int = 2, html_only: bool = False,
          master_path: Path | None = None, style: str = "ats", theme: str = "emerald") -> int:
    doc = load_json(profile_path)
    problems = validate(doc)
    if style not in ("ats", "designed"):
        problems.append(f"Unknown style '{style}'. Use ats or designed.")
    if theme not in THEMES:
        problems.append(f"Unknown theme '{theme}'. Use one of: {', '.join(THEMES)}.")
    if master_path:
        master = load_json(master_path)
        if lang_of(master) != lang_of(doc):
            problems.append(f"--master {master_path} is in another language than {profile_path}.")
        else:
            problems += fact_gate(doc, master)
    if problems:
        print("build_cv: FAILED, fix the profile first:")
        for p in problems:
            print("  - " + p)
        return 1
    lang = lang_of(doc)
    if lang == "ar":
        removed = sum(len(DIACRITICS.findall(v)) for _, v in walk_strings(doc))
        doc = strip_diacritics(doc)
        if removed:
            print(f"build_cv: removed {removed} Arabic diacritics (tashkeel) so ATS can read every word")
    out_pdf = out_pdf.resolve()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    html_path = out_pdf.with_suffix(".html")
    name = (doc.get("basics") or {}).get("name", "CV")
    if style == "designed":
        photo, note = photo_data_uri((doc.get("basics") or {}).get("image"), PRIVATE)
        if note:
            print(f"build_cv: {note}")
        body = render_designed(doc, photo)
    else:
        body = render_body(doc)
    if lang == "ar":
        body = isolate_latin(body)
    if style == "designed":
        page = page_html(lang, f"{name} CV", body, "cv-designed.css", theme)
    else:
        page = page_html(lang, f"{name} CV", body, "cv.css")
    html_path.write_text(page, encoding="utf-8")
    print(f"build_cv: profile checks passed{' and every fact is in the master profile' if master_path else ''}")
    print(f"build_cv: HTML written {html_path}")
    if html_only:
        return 0
    from render_pdf import render
    from pdf_text_fix import fix_pdf
    from check_pdf import check
    try:
        render(html_path, out_pdf)
    except RuntimeError as exc:
        print(f"build_cv: FAILED to print the PDF: {exc}")
        return 1
    fixed = fix_pdf(out_pdf)
    print(f"build_cv: PDF written {out_pdf} ({fixed} Arabic text-map entries normalized)")
    ok, lines = check(out_pdf, doc, max_pages)
    print(f"check_pdf: {'PASS' if ok else 'FAIL'}")
    for line in lines:
        print("  - " + line)
    return 0 if ok else 1


def main(argv=None) -> int:
    utf8_console()
    parser = argparse.ArgumentParser(description="Build an English or Arabic CV PDF from a profile JSON.")
    parser.add_argument("profile", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="output PDF path")
    parser.add_argument("--max-pages", type=int, default=2)
    parser.add_argument("--html-only", action="store_true", help="only validate and write the HTML preview")
    parser.add_argument("--master", type=Path, help="master profile: fail if the tailored CV adds any number, "
                        "employer, title, date or school that is not in it")
    parser.add_argument("--style", choices=["ats", "designed"], default="ats",
                        help="ats (default): for online portals. designed: for a person (e-mail, LinkedIn message, interview)")
    parser.add_argument("--theme", choices=list(THEMES), default="emerald", help="colour theme of the designed style")
    args = parser.parse_args(argv)
    return build(args.profile, args.out, args.max_pages, args.html_only, args.master, args.style, args.theme)


if __name__ == "__main__":
    sys.exit(main())
