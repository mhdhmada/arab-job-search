"""Designed CV layout: a side column, initials or a photo, number cards and skill chips.

Used by `tools/build_cv.py --style designed --theme emerald|plum|graphite`. It goes to a person
(an e-mail, a LinkedIn message, an interview). Online job portals get the ATS CV (the default style).

The HTML order is: header, summary, number cards, experience, then the side column (contact,
education, skills, languages, certificates), then projects, volunteering, awards and personal details.
CSS grid puts the side column next to both parts, and the PDF text keeps the ATS heading order.
No element is positioned (relative or absolute): positioned boxes print their text out of reading order.
"""

from __future__ import annotations

import re

from common import esc, fmt_month, fmt_range, lang_of, ltr

THEMES = ("emerald", "plum", "graphite")

TEXT = {
    "en": {"summary": "Professional Summary", "work": "Experience", "education": "Education",
           "skills": "Skills", "languages": "Languages", "certificates": "Certifications",
           "projects": "Projects", "volunteer": "Volunteering", "awards": "Awards",
           "details": "Personal Details", "contact": "Contact", "email": "Email", "phone": "Phone",
           "web": "Website", "base": "Based in", "in": "in", "comma": ", "},
    "ar": {"summary": "الملخص المهني", "work": "الخبرة العملية", "education": "التعليم",
           "skills": "المهارات", "languages": "اللغات", "certificates": "الشهادات المهنية",
           "projects": "المشاريع", "volunteer": "العمل التطوعي", "awards": "الجوائز",
           "details": "بيانات شخصية", "contact": "التواصل", "email": "البريد", "phone": "الهاتف",
           "web": "الموقع", "base": "مكان الإقامة", "in": "في", "comma": "، "},
}


def initials(name: str) -> str:
    letters = [w[0] for w in name.split()[:2]]
    # Joined Arabic initials ("رح") read as a word, so they get a space ("ر ح").
    if any("\u0600" <= c <= "\u06FF" for c in letters):
        return " ".join(letters)
    return "".join(letters).upper()


def _bullets(items) -> str:
    items = [i for i in (items or []) if str(i).strip()]
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>" if items else ""


def _entry(title: str, when: str, org: str = "", desc: str = "", highlights=None) -> str:
    return (f'<div class="job"><div class="job-head"><span class="role">{esc(title)}</span>'
            f'<span class="when">{esc(when)}</span></div>'
            + (f'<p class="org">{org}</p>' if org else "")
            + (f'<p class="desc">{esc(desc)}</p>' if desc else "")
            + _bullets(highlights) + "</div>")


def render_designed(doc: dict, photo_uri: str | None = None) -> str:
    lang = lang_of(doc)
    t = TEXT[lang]
    b = doc.get("basics") or {}
    loc = b.get("location") or {}
    custom = doc.get("custom") or {}

    # Main column, part 1: header, summary, number cards, experience.
    a = [f'<header><h1>{esc(b.get("name"))}</h1>']
    if b.get("label"):
        a.append(f'<p class="title">{esc(b["label"])}</p>')
    a.append('<div class="bar"></div></header>')
    if b.get("summary"):
        a.append(f'<section><h2>{t["summary"]}</h2><p class="summary">{esc(b["summary"])}</p></section>')
    stats = [s for s in custom.get("cvStats") or [] if s.get("value") and s.get("label")]
    if stats:
        a.append('<div class="stats">' + "".join(
            f'<div class="stat"><b>{esc(s["value"])}</b><span>{esc(s["label"])}</span></div>' for s in stats) + "</div>")
    jobs = []
    for j in doc.get("work") or []:
        org = esc(t["comma"].join(x for x in (j.get("name"), j.get("location")) if x))
        jobs.append(_entry(j.get("position"), fmt_range(j.get("startDate"), j.get("endDate"), lang),
                           org, j.get("summary") or "", j.get("highlights")))
    if jobs:
        a.append(f'<section><h2>{t["work"]}</h2>{"".join(jobs)}</section>')

    # Side column: photo or initials, contact, education, skills, languages, certificates.
    s = []
    if photo_uri:
        s.append(f'<div class="photo"><img src="{photo_uri}" alt=""></div>')
    elif b.get("name"):
        s.append(f'<div class="mono">{esc(initials(b["name"]))}</div>')
    contact = []
    if b.get("email"):
        contact.append((t["email"], ltr(b["email"])))
    if b.get("phone"):
        contact.append((t["phone"], ltr(b["phone"])))
    if b.get("url"):
        contact.append((t["web"], ltr(re.sub(r"^https?://(www\.)?", "", b["url"]).rstrip("/"))))
    for p in b.get("profiles") or []:
        if p.get("url"):
            contact.append((esc(p.get("network") or t["web"]), ltr(re.sub(r"^https?://(www\.)?", "", p["url"]).rstrip("/"))))
    place = t["comma"].join(x for x in (loc.get("city"), loc.get("country") or loc.get("region")) if x)
    if place:
        contact.append((t["base"], esc(place)))
    if contact:
        s.append(f'<section class="contact"><h3>{t["contact"]}</h3>' + "".join(
            f'<div class="item"><span class="k">{k}</span><span>{v}</span></div>' for k, v in contact) + "</section>")
    edu = []
    for e in doc.get("education") or []:
        degree = e.get("studyType") or ""
        if e.get("area"):
            degree = f"{degree} {t['in']} {e['area']}" if degree else e["area"]
        when = fmt_range(e.get("startDate"), e.get("endDate"), lang) if e.get("startDate") else fmt_month(e.get("endDate"), lang)
        sub = t["comma"].join(x for x in (e.get("institution"), e.get("location")) if x)
        extra = t["comma"].join(x for x in (when, e.get("score")) if x)
        courses = t["comma"].join(c for c in e.get("courses") or [] if c)
        edu.append(f'<div class="edu"><p class="t">{esc(degree)}</p><p class="s">{esc(sub)}</p><p class="d">{esc(extra)}</p>'
                   + (f'<p class="s courses">{esc(courses)}</p>' if courses else "") + "</div>")
    if edu:
        s.append(f'<section><h3>{t["education"]}</h3>{"".join(edu)}</section>')
    groups = []
    for g in doc.get("skills") or []:
        # dir="auto": a Latin chip stays left-to-right inside an Arabic page ("Python (pandas)").
        chips = "".join(f'<span dir="auto">{esc(k)}</span>' for k in g.get("keywords") or [] if k)
        if g.get("name") or chips:
            groups.append((f'<p class="group">{esc(g["name"])}</p>' if g.get("name") else "")
                          + (f'<div class="tags">{chips}</div>' if chips else ""))
    if groups:
        s.append(f'<section><h3>{t["skills"]}</h3>{"".join(groups)}</section>')
    langs = "".join(f'<div class="row"><span>{esc(x.get("language"))}</span><span>{esc(x.get("fluency") or "")}</span></div>'
                    for x in doc.get("languages") or [] if x.get("language"))
    if langs:
        s.append(f'<section class="lang"><h3>{t["languages"]}</h3>{langs}</section>')
    certs = "".join(
        f'<div class="cert"><p class="t">{esc(c.get("name"))}</p>'
        f'<p class="s">{esc(t["comma"].join(x for x in (c.get("issuer"), fmt_month(c.get("date"), lang)) if x))}</p></div>'
        for c in doc.get("certificates") or [] if c.get("name"))
    if certs:
        s.append(f'<section><h3>{t["certificates"]}</h3>{certs}</section>')

    # Main column, part 2: projects, volunteering, awards, personal details.
    m = []
    projects = []
    for p in doc.get("projects") or []:
        when = fmt_range(p.get("startDate"), p.get("endDate"), lang) if p.get("startDate") else ""
        projects.append(_entry(p.get("name"), when, ltr(p["url"]) if p.get("url") else "",
                               p.get("summary") or p.get("description") or "", p.get("highlights")))
    if projects:
        m.append(f'<section><h2>{t["projects"]}</h2>{"".join(projects)}</section>')
    vol = []
    for v in doc.get("volunteer") or []:
        when = fmt_range(v.get("startDate"), v.get("endDate"), lang) if v.get("startDate") else ""
        vol.append(_entry(t["comma"].join(x for x in (v.get("position"), v.get("organization")) if x), when, "",
                          v.get("summary") or "", v.get("highlights")))
    if vol:
        m.append(f'<section><h2>{t["volunteer"]}</h2>{"".join(vol)}</section>')
    awards = [f"<li>{esc(t['comma'].join(x for x in (w.get('title'), w.get('awarder'), fmt_month(w.get('date'), lang)) if x))}</li>"
              for w in doc.get("awards") or [] if w.get("title")]
    if awards:
        m.append(f'<section><h2>{t["awards"]}</h2><ul>{"".join(awards)}</ul></section>')
    details = [d for d in custom.get("cvDetails") or [] if d.get("label") and d.get("value")]
    if details:
        m.append(f'<section><h2>{t["details"]}</h2><div class="details">' + "".join(
            f'<div><span class="k">{esc(d["label"])}</span><span class="v">{esc(d["value"])}</span></div>' for d in details)
            + "</div></section>")

    return (f'<div class="page"><main class="main-a">{"".join(a)}</main>'
            f'<aside class="side">{"".join(s)}</aside>'
            f'<div class="main-b">{"".join(m)}</div></div>')
