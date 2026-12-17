#!/usr/bin/env python3
"""Check one job posting before you spend time on it.

Runs, in order:
  1. integrity: hidden text, invisible characters and instructions aimed at an AI
     (tools/posting_guard.py from upstream ai-job-search, plus Arabic phrases);
  2. eligibility: nationals-only wording, "preference for nationals", and visa
     wording such as "transferable iqama" or "must be in the UAE";
  3. freshness: "posted 45 days ago", "منذ 3 أيام", a posting date, or "no longer
     accepting applications";
  4. scam signals: fees, deposits, passport copies, WhatsApp-only contact.
It advises and quotes the posting; it never applies and never contacts anyone.

Usage:
  python tools/job_check.py --in posting.txt [--country SA] [--profile my/profile/profile.en.json]
                            [--posted 2026-12-01] [--today 2026-12-16] [--save my/jobs/001] [--json]
  (or pipe the text in: ... | python tools/job_check.py --country AE)
Verdict: STOP (do not apply), CHECK (read the flags first) or GO.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_json, utf8_console  # noqa: E402
import posting_guard  # noqa: E402  (vendored from upstream, unchanged)

RULES_PATH = ROOT / "knowledge" / "rules" / "eligibility.json"
FRESH_DAYS, OK_DAYS, STALE_DAYS = 14, 30, 60
UNITS = {"day": 1, "days": 1, "week": 7, "weeks": 7, "month": 30, "months": 30, "hour": 0, "hours": 0,
         "يوم": 1, "أيام": 1, "ايام": 1, "يومين": 2, "أسبوع": 7, "اسبوع": 7, "أسابيع": 7, "اسابيع": 7,
         "أسبوعين": 14, "اسبوعين": 14, "شهر": 30, "أشهر": 30, "اشهر": 30, "شهور": 30, "شهرين": 60,
         "ساعة": 0, "ساعات": 0}
AGE_EN = re.compile(r"(?:posted|reposted|active|published)?\s*(\d+)\+?\s*(hours?|days?|weeks?|months?)\s+ago", re.I)
AGE_AR = re.compile(r"(?:منذ|قبل)\s+(\d+)?\s*(يومين|أسبوعين|اسبوعين|شهرين|يوم|أيام|ايام|أسبوع|اسبوع|أسابيع|اسابيع|شهر|أشهر|اشهر|شهور|ساعة|ساعات)")
DATE_LEAD = r"(?:posted|date posted|posted on|publication date|published|released|release date|released date|تاريخ النشر|تاريخ الإعلان|نشر في)"
DATE_ISO = re.compile(DATE_LEAD + r"[^0-9]{0,15}(\d{4}-\d{2}-\d{2})", re.I)
DATE_DMY = re.compile(DATE_LEAD + r"[^0-9]{0,15}(\d{1,2})[/.](\d{1,2})[/.](\d{4})", re.I)
# Machine-readable dates in page data (schema.org JobPosting, applicant-system JSON).
DATA_DATE_KEYS = ("datePosted", "first_published", "releasedDate", "publishedDate", "postedDate",
                  "posted_at", "published_at", "createdAt", "updated_at")  # most specific first
DATE_DATA = {k: re.compile(r"[\"']?" + k + r"[\"']?\s*[:=]\s*[\"']?(\d{4}-\d{2}-\d{2})") for k in DATA_DATE_KEYS}

COUNTRY_WORDS = {"SA": ["saudi", "ksa", "السعودية"], "AE": ["uae", "dubai", "abu dhabi", "الإمارات", "دبي"],
                 "KW": ["kuwait", "الكويت"], "QA": ["qatar", "doha", "قطر"], "BH": ["bahrain", "البحرين"],
                 "OM": ["oman", "muscat", "عمان", "مسقط"]}


def load_rules() -> dict:
    with open(RULES_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def norm(text: str) -> str:
    text = text.casefold()
    text = re.sub("[\u064B-\u0652\u0640]", "", text)  # tashkeel and tatweel
    text = text.replace("\u2019", "'")
    return re.sub(r"\s+", " ", text)


def find_phrases(text: str, phrases: list[str], not_followed_by: list[str] | None = None) -> list[str]:
    """Return the lines of text that contain any phrase (whole-word match)."""
    hits = []
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    guard = ""
    if not_followed_by:
        guard = r"(?!\s+(?:" + "|".join(re.escape(w) for w in not_followed_by) + r")\b)"
    for phrase in phrases:
        p = re.escape(norm(phrase))
        pat = re.compile(rf"(?<![\w]){p}(?![\w]){guard}")
        for line in lines:
            if pat.search(norm(line)):
                quote = line if len(line) <= 160 else line[:157] + "..."
                if quote not in hits:
                    hits.append(quote)
    return hits


def profile_facts(profile: dict | None) -> tuple[set[str], dict[str, str]]:
    if not profile:
        return set(), {}
    custom = profile.get("custom") or {}
    citizenships = {c.upper() for c in custom.get("citizenships") or []}
    auth = {}
    for entry in custom.get("workAuthorization") or []:
        if entry.get("country"):
            auth[entry["country"].upper()] = (entry.get("status") or "").lower()
    return citizenships, auth


def eligibility(text: str, rules: dict, country: str | None, citizenships: set[str], auth: dict) -> dict:
    result = {"verdict": "PASS", "nationals_only": [], "nationals_preferred": [], "visa_flags": [], "notes": []}
    exclusions = rules.get("nationals_only_not_followed_by") or []
    quoted = set()
    for code, phrases in sorted(rules["nationals_only"].items(), key=lambda kv: kv[0] == "ANY"):
        for quote in find_phrases(text, phrases, exclusions):
            if quote in quoted:
                continue
            quoted.add(quote)
            target = code if code != "ANY" else (country or "ANY")
            result["nationals_only"].append({"country": target, "quote": quote})
    if result["nationals_only"]:
        targets = {h["country"] for h in result["nationals_only"]}
        if citizenships and targets <= citizenships:
            result["notes"].append("Nationals-only wording found, and the profile says you hold that citizenship.")
        else:
            result["verdict"] = "FAIL"
    preferred = find_phrases(text, rules["nationals_preferred"])
    if preferred:
        result["nationals_preferred"] = preferred
        if result["verdict"] == "PASS":
            result["verdict"] = "FLAG"
    visa = find_phrases(text, rules["visa_flags"])
    if visa:
        result["visa_flags"] = visa
        if result["verdict"] == "PASS":
            result["verdict"] = "FLAG"
        no_sponsor = [q for q in visa if re.search(r"sponsor|كفالة", q, re.I)]
        if no_sponsor and country and auth.get(country) == "needs_sponsorship":
            result["verdict"] = "FAIL"
            result["notes"].append("The posting limits sponsorship and the profile says you need sponsorship there.")
    if country and country not in auth and country not in citizenships and country != "REMOTE":
        result["notes"].append(f"Your work authorization for {country} is not in the profile. Ask the user.")
    return result


def date_in_page_data(raw: str):
    """Find a posting date in structured page data before the HTML is cleaned away."""
    for key in DATA_DATE_KEYS:
        for m in DATE_DATA[key].finditer(raw):
            try:
                return dt.date.fromisoformat(m.group(1)), m.group(0).strip()
            except ValueError:
                continue
    return None, None


def freshness(text: str, rules: dict, today: dt.date, posted: dt.date | None, posted_note: str | None = None) -> dict:
    closed = find_phrases(text, rules["closed_signals"])
    if closed:
        return {"verdict": "CLOSED", "age_days": None, "evidence": closed[:3]}
    age, evidence = None, []
    if posted:
        age, evidence = (today - posted).days, [posted_note or f"posted date given: {posted.isoformat()}"]
    else:
        for m in DATE_ISO.finditer(text):
            try:
                d = dt.date.fromisoformat(m.group(1))
                age, evidence = (today - d).days, [m.group(0).strip()]
                break
            except ValueError:
                pass
        if age is None:
            for m in DATE_DMY.finditer(text):
                try:
                    d = dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
                    age, evidence = (today - d).days, [m.group(0).strip()]
                    break
                except ValueError:
                    pass
        if age is None:
            m = AGE_EN.search(text)
            if m:
                age, evidence = int(m.group(1)) * UNITS[m.group(2).lower()], [m.group(0).strip()]
        if age is None:
            m = AGE_AR.search(text)
            if m:
                n = int(m.group(1)) if m.group(1) else 1
                unit = m.group(2)
                age = UNITS[unit] if unit in ("يومين", "أسبوعين", "اسبوعين", "شهرين") else n * UNITS[unit]
                evidence = [m.group(0).strip()]
    if age is None:
        return {"verdict": "UNKNOWN", "age_days": None,
                "evidence": ["No posting date found. Open the employer's own careers page and confirm it is open."]}
    if age < 0:
        return {"verdict": "UNKNOWN", "age_days": age, "evidence": evidence + ["The date is in the future; check it."]}
    if age <= FRESH_DAYS:
        verdict = "FRESH"
    elif age <= OK_DAYS:
        verdict = "OK"
    elif age <= STALE_DAYS:
        verdict = "STALE"
    else:
        verdict = "LIKELY_CLOSED"
    # Store an absolute date: "3 days ago" in a saved page would otherwise stay 3 days old forever.
    return {"verdict": verdict, "age_days": age, "posted_date": (today - dt.timedelta(days=age)).isoformat(),
            "evidence": evidence}


def run(raw: str, country: str | None, profile: dict | None, today: dt.date, posted: dt.date | None) -> dict:
    rules = load_rules()
    cleaned, guard = posting_guard.guard(raw, "auto")
    arabic_injection = find_phrases(cleaned, rules["injection_ar"])
    citizenships, auth = profile_facts(profile)
    elig = eligibility(cleaned, rules, country, citizenships, auth)
    note = None
    if posted is None:
        posted, found = date_in_page_data(raw)
        note = f"date in page data: {found}" if found else None
    fresh = freshness(cleaned, rules, today, posted, note)
    scam = find_phrases(cleaned, rules["scam_signals"])
    integrity_alarm = guard.get("verdict", "").startswith("posting_guard: \u26A0") or bool(arabic_injection)
    if not cleaned.strip():
        overall = "STOP"
        reasons = ["The posting has no readable text."]
    else:
        reasons = []
        if elig["verdict"] == "FAIL":
            reasons.append("Not eligible: nationals-only or sponsorship conflict (quotes below).")
        if fresh["verdict"] == "CLOSED":
            reasons.append("The posting says it is closed.")
        if scam:
            reasons.append("Scam signals: never pay a fee or send ID documents before a verified offer.")
        if integrity_alarm:
            reasons.append("The posting contains text aimed at an AI or hidden characters. Read it yourself.")
        stop = elig["verdict"] == "FAIL" or fresh["verdict"] == "CLOSED" or bool(scam)
        check = (elig["verdict"] == "FLAG" or fresh["verdict"] in ("STALE", "LIKELY_CLOSED", "UNKNOWN")
                 or integrity_alarm or bool(elig["notes"]))
        overall = "STOP" if stop else ("CHECK" if check else "GO")
    return {
        "overall": overall,
        "reasons": reasons,
        "country": country,
        "integrity": {"posting_guard": guard.get("verdict"), "instruction_like": guard.get("instruction_like", []),
                      "arabic_instruction_like": arabic_injection, "hidden_urls": guard.get("hidden_urls", [])},
        "eligibility": elig,
        "freshness": fresh,
        "scam_signals": scam,
        "checked_on": today.isoformat(),
    }, cleaned


def print_report(report: dict) -> None:
    print(f"job_check: {report['overall']}")
    for reason in report["reasons"]:
        print(f"  ! {reason}")
    integ = report["integrity"]
    print(f"  integrity: {integ['posting_guard']}")
    for q in integ["instruction_like"] + integ["arabic_instruction_like"]:
        print(f'    quote: "{q}"')
    el = report["eligibility"]
    print(f"  eligibility: {el['verdict']}")
    for h in el["nationals_only"]:
        print(f'    nationals only ({h["country"]}): "{h["quote"]}"')
    for q in el["nationals_preferred"]:
        print(f'    preference for nationals: "{q}"')
    for q in el["visa_flags"]:
        print(f'    visa or location wording: "{q}"')
    for n in el["notes"]:
        print(f"    note: {n}")
    fr = report["freshness"]
    days = fr.get("age_days")
    age = "" if days is None else f", about {days} day{'' if days == 1 else 's'} old"
    if fr.get("posted_date"):
        age += f" (posted about {fr['posted_date']}; next time pass --posted {fr['posted_date']})"
    print(f"  freshness: {fr['verdict']}{age}")
    for e in fr["evidence"]:
        print(f'    evidence: "{e}"')
    if report["scam_signals"]:
        print("  scam signals:")
        for q in report["scam_signals"]:
            print(f'    quote: "{q}"')


def main(argv=None) -> int:
    utf8_console()
    parser = argparse.ArgumentParser(description="Check a job posting: integrity, eligibility, freshness, scams.")
    parser.add_argument("--in", dest="infile", type=Path, help="posting text or saved HTML (default: stdin)")
    parser.add_argument("--country", help="two-letter code of the job's country, or REMOTE")
    parser.add_argument("--profile", type=Path, help="your profile JSON (citizenships and work authorization)")
    parser.add_argument("--posted", help="posting date if you know it, YYYY-MM-DD")
    parser.add_argument("--today", help="override today's date, YYYY-MM-DD")
    parser.add_argument("--save", type=Path, help="folder to save posting.txt and check.json")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.infile:
        raw = args.infile.read_bytes().decode("utf-8", errors="replace")
    else:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    posted = dt.date.fromisoformat(args.posted) if args.posted else None
    profile = load_json(args.profile) if args.profile else None
    country = args.country.upper() if args.country else None
    report, cleaned = run(raw, country, profile, today, posted)
    if args.save:
        args.save.mkdir(parents=True, exist_ok=True)
        (args.save / "posting.txt").write_text(cleaned, encoding="utf-8")
        (args.save / "check.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_report(report)
        if args.save:
            print(f"  saved: {args.save / 'posting.txt'} and check.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
