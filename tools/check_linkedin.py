#!/usr/bin/env python3
"""Check LinkedIn drafts before you paste them: length limits, facts and writing style.

Reads one local draft file and your profile. It never opens LinkedIn, uses no network and writes nothing.

A draft file is Markdown with these headings only, one block to copy under each:
  ## Headline
  ## About
  ## Experience: <job title> | <employer>     (both exactly as in the profile)
  ## Skills                                   (one per line, starting with "- ")
  ## Post: <short name>
Lines that start with ">" are notes for you (where to paste). They are not checked and not copied.

FAIL: a text over the limit, a number that is not in the profile or the --facts files, a skill that is not in the
profile's skills, certificates or languages, a job that is not in the profile, a text the user keeps private
(--private), a dash, emoji, exclamation mark, placeholder, Markdown sign or engagement bait, or a text that says you
are looking for work while the profile has a current job (--job-search-ok, one heading at a time, after the user agrees).
NOTE: things to look at: a headline with no title from the profile, a missing part, worn-out words, contact details,
many hashtags.

What it cannot see: whether a known number is used for the right thing, claims in words, and unusual ways to say
"I want a new job" or to ask for likes. Claude and you read the text for those.
The limits and their sources are in knowledge/guides/linkedin.md.

Usage:
  python tools/check_linkedin.py my/linkedin/profile.en.md --profile my/profile/profile.en.json
  python tools/check_linkedin.py my/linkedin/posts.ar.md --profile my/profile/profile.ar.json --facts my/profile/stories.md
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_cv import ARABIC_INDIC, DASHES, DIACRITICS, INVISIBLE, NUMBER  # noqa: E402
from common import load_json, utf8_console  # noqa: E402

LIMITS = {"Headline": 220, "About": 2600, "Experience": 2000, "Post": 3000}
MAX_TITLE = 100
MAX_SKILLS = 100
MAX_HASHTAGS = 3

HEADING_LINE = re.compile(r"^##\s", re.M)
HEADING = re.compile(r"^##\s+(.+?)\s*$")
EMAIL = re.compile(r"[\w.+-]+@(?:[\w-]+\.)+[A-Za-z]{2,}")
URL = re.compile(r"(?:https?://|www\.)\S+")
PHONE = re.compile(r"(?<![\w.,])(?:\+|00|0)\d[\d ()]{6,}\d")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")
MARKDOWN = re.compile(r"\*\*|__|`|\]\(|^#{1,6}\s", re.M)
PLACEHOLDER = re.compile(r"\[[^\]\n]*\]")

BAIT = re.compile(
    r"\b(?:comment|type|drop|write)\b[^.\n]{0,40}\b(?:below|comments|and i(?:'ll| will))\b"
    r"|\b(?:agree|thoughts)\s*\?|\bwhat do you think\b|\bwho else\b|\btag (?:a|an|someone|your)\b|\blet me know in\b"
    r"|\b(?:like|share|repost|save)(?: and \w+)? (?:this|if)\b|\bfollow me\b|\bfollow for\b|\bdm me\b"
    r"|\bاكتب(?:وا|ي)? (?:لي )?(?:كلمة|في التعليقات)|\bعلق(?:وا|ي)? (?:ب|على هذا)|\b(?:منشن|تاغ|لايك)\b"
    r"|\b(?:ضع|اترك|حط)(?:وا|ي)? (?:تعليق|إعجاب|لايك)|\bتابع(?:ني|وني|يني)\b"
    r"|\b(?:أخبر|خبر|قول)(?:ني|وني|يني|وا لي)\b|\bفي التعليقات\b"
    r"|\b(?:أعد|أعيدوا|أعيدي) (?:ال)?نشر|\bشارك(?:وا|ي|ونا|نا|وني|ني)? (?:هذا |ال)منشور"
    r"|\bشارك(?:وا|ي|ونا|نا|وني|ني) (?:رأي|آراء|تجر|تجارب)|\bما رأيك(?:م)?\s*؟|\bهل توافق", re.I)
WORN = re.compile(
    r"\b(?:passionate|dynamic|results-driven|synergy|go-getter|hard-working|game[- ]chang\w+|thrilled|"
    r"excited to (?:announce|share)|guru|ninja|rockstar|world-class|visionary|revolutionary)\b"
    r"|\b(?:شغوفة?|متحمسة? ل|نقلة نوعية|ثورية?|مذهلة?|خارقة?|يسعدني أن أعلن|فخورة? بالإعلان)", re.I)
# A noun phrase of up to 5 words with no preposition in it: "a senior data", not "errors in".
_EN_WORDS = r"(?:(?!(?:to|in|that|of|for|at|on|with)\b)[\w-]+\s+){0,5}"
_AR_JOB = r"(?:\w+ )?(?:وظيفة|وظائف|فرصة|فرص|عمل جديد|دور جديد|تحد جديد)\b"
JOB_SEARCH = re.compile(
    r"\bopen (?:to|for) (?:work|new|roles?|opportunit\w+|offers|relocat\w+)\b|\bjob (?:search|hunt\w*|market)\b|\bnotice period\b"
    r"|#opentowork|\bready to relocate\b|\brelocat(?:e|ing|ion) to\b"
    r"|(?<!was )(?<!were )\b(?:looking for|seeking|searching for|exploring|interested in)\s+" + _EN_WORDS +
    r"(?:roles?|jobs?|positions?|opportunit\w+|challenges?|employers?|work)\b(?! orders)"
    r"|\bavailable (?:immediately|for (?:work|hire)|to start)\b|\bnext (?:role|job|challenge|position)\b"
    r"|(?<!كنت )\b[أا]بحث (?:\S+ ){0,3}عن (?:عمل\b|" + _AR_JOB + r")|\bالبحث عن (?:عمل\b|" + _AR_JOB + r")"
    r"|\b(?:أتطلع|أطمح) (?:إلى|ل)\s?" + _AR_JOB + r"|\bمهتمة? ب(?:ال)?(?:وظائف|وظيفة|فرص|فرصة|عمل)"
    r"|\bهدفي (?:\S+ ){0,2}(?:وظيفة|فرصة|العمل)\b|\b(?:الانتقال|للانتقال) (?:إلى|ل)|\bجاهزة? (?:للعمل|للبدء)"
    r"|\bمتاحة? (?:للعمل|للتوظيف|فورا|لبدء)|\bمنفتحة? على|\bفترة الإشعار", re.I)
CURRENT = re.compile(r"^\d{4}")  # an endDate that does not start with a year ("Present") is a current job


def length(text: str) -> int:
    """Count as web pages do (UTF-16 units): an emoji counts as two, spaces and line breaks count too."""
    return len(text.encode("utf-16-le")) // 2


def norm(text) -> str:
    return re.sub(r"\s+", " ", DIACRITICS.sub("", str(text or ""))).strip().casefold()


def sections(text: str) -> list[tuple[str, str]]:
    """[(heading, text to paste)]. Text before the first heading and ">" notes are left out."""
    found: list[tuple[str, list[str]]] = []
    for line in text.lstrip("\ufeff").splitlines():
        m = HEADING.match(line)
        if m:
            found.append((m.group(1), []))
        elif found and not line.startswith(">"):
            found[-1][1].append(line.rstrip())
    return [(head, "\n".join(lines).strip()) for head, lines in found]


def profile_strings(node, key: str = "") -> list[str]:
    """Every text in the profile except contact details, which are not facts about the work."""
    if isinstance(node, dict):
        return [s for k, v in node.items() if k not in ("email", "phone", "url", "image", "meta", "profiles")
                for s in profile_strings(v, k)]
    if isinstance(node, list):
        return [s for v in node for s in profile_strings(v, key)]
    return [str(node)] if node is not None else []


def numbers(text: str) -> set[str]:
    return {n.replace(",", "") for n in NUMBER.findall(text)}


def check(text: str, profile: dict, facts: str = "", job_search_ok=(), private=()) -> tuple[list[str], list[str], list[str]]:
    """Returns (problems, notes, one size line per section).

    job_search_ok: headings that may say the user is looking for work. private: texts that must not appear.
    """
    problems, notes, sizes = [], [], []
    known = "\n".join(profile_strings(profile))
    known_numbers = numbers(known) | numbers(ISO_DATE.sub(" ", facts))  # a date a story was told is not a fact
    known_skills = norm("\n".join(profile_strings([profile.get(k) for k in ("skills", "certificates", "languages")])))
    titles = [norm(j.get("position")) for j in profile.get("work") or []]
    titles += [norm(r) for r in ((profile.get("custom") or {}).get("targets") or {}).get("roles") or []]
    titles.append(norm(str((profile.get("basics") or {}).get("label") or "").split("|")[0]))
    ok_heads = {norm(h) for h in job_search_ok}
    jobs = {(norm(j.get("position")), norm(j.get("name"))) for j in profile.get("work") or []}
    has_job = any(not CURRENT.match(str(j.get("endDate") or "")) for j in profile.get("work") or [])
    parts = sections(text)
    if not parts:
        problems.append('No "## " headings found. See the format at the top of tools/check_linkedin.py.')

    heads = [norm(h) for h, _ in parts]
    for head in sorted({h for h, _ in parts if heads.count(norm(h)) > 1}):
        problems.append(f'"{head}": this heading is there more than once.')
    intro = HEADING_LINE.split(text, maxsplit=1)[0]
    if parts and any(line.strip() and line.strip("\ufeff")[0] not in "#>" for line in intro.splitlines()):
        notes.append("There is text before the first heading. It is not checked: move it under a heading or remove it.")
    if "headline" in heads or "about" in heads:
        wanted = ["Headline", "About", "Skills"]
        wanted += [f"Experience: {j.get('position')} | {j.get('name')}" for j in profile.get("work") or []]
        for want in wanted:
            if re.sub(r"\s*\|\s*", " | ", norm(want)) not in [re.sub(r"\s*\|\s*", " | ", h) for h in heads]:
                notes.append(f"{want}: not in this file.")

    for head, body in parts:
        kind = head.split(":", 1)[0].strip()
        if kind not in (*LIMITS, "Skills"):
            problems.append(f'"{head}": unknown heading. Use Headline, About, Experience, Skills or Post.')
            continue
        if not body:
            problems.append(f"{head}: empty.")
            continue
        if kind == "Skills":
            skills = [line.lstrip("- ").strip() for line in body.splitlines() if line.strip()]
            sizes.append(f"{head}: {len(skills)} of {MAX_SKILLS} skills")
            if len(skills) > MAX_SKILLS:
                problems.append(f"{head}: {len(skills)} skills, the limit is {MAX_SKILLS}.")
            seen = set()
            for skill in skills:
                key = norm(skill)
                if key in seen:
                    problems.append(f'{head}: "{skill}" is listed twice.')
                seen.add(key)
                if not re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", known_skills):
                    problems.append(f'{head}: "{skill}" is not in the skills, certificates or languages of the profile. Remove it, or add it there if it is true.')
        else:
            size, limit = length(body), LIMITS[kind]
            sizes.append(f"{head}: {size} of {limit} characters")
            if size > limit:
                problems.append(f"{head}: {size} characters, {size - limit} over the limit of {limit}.")
            if kind == "Headline" and "\n" in body:
                problems.append(f"{head}: must be one line.")
            if kind == "Headline" and not any(t and t in norm(body) for t in titles):
                notes.append(f"{head}: has no job title or target role from the profile. Is the title true?")
            if kind == "Post" and not head.partition(":")[2].strip():
                problems.append(f'"{head}": give the post a short name, as in "## Post: Monthly report".')
        if kind == "Experience":
            title, _, employer = head.partition(":")[2].partition("|")
            if (norm(title), norm(employer)) not in jobs:
                problems.append(f'"{head}": no job in the profile has exactly this title and employer.')
            if length(title.strip()) > MAX_TITLE:
                problems.append(f'"{head}": the job title is over {MAX_TITLE} characters.')

        if EMAIL.search(body) or PHONE.search(body):
            notes.append(f"{head}: has an e-mail or phone number. Everyone can see it there: keep it only if the user wants that.")
        plain = PHONE.sub(" ", URL.sub(" ", EMAIL.sub(" ", body)))
        for n in sorted(numbers(plain) - known_numbers):
            problems.append(f"{head}: the number {n} is not in the profile or the facts files. Remove it or ask the user.")
        for secret in private:
            if re.search(r"(?<![\w.])" + re.escape(norm(secret)) + r"(?!\w|\.\d)", norm(body)):
                problems.append(f'{head}: "{secret}" is on the list of things the user does not want public.')
        for pattern, what in ((DASHES, "an em or en dash"), (ARABIC_INDIC, "Arabic-Indic digits (use 0-9)"),
                              (INVISIBLE, "a hidden character"), (EMOJI, "an emoji"), (re.compile("!"), "an exclamation mark"),
                              (PLACEHOLDER, "a placeholder that is still open"),
                              (MARKDOWN, "a Markdown sign, which LinkedIn shows as it is"), (BAIT, "engagement bait")):
            m = pattern.search(plain)
            if m:
                shown = m.group(0) if m.group(0).isprintable() else f"U+{ord(m.group(0)[0]):04X}"
                problems.append(f"{head}: {what}: {shown}")
        for word in sorted({m.group(0) for m in WORN.finditer(plain)}):
            notes.append(f'{head}: worn-out word "{word}". Say the fact instead, unless it is a technical term.')
        tags = len(re.findall(r"(?<!\w)#\w+", plain))
        if tags > MAX_HASHTAGS:
            notes.append(f"{head}: {tags} hashtags. Up to {MAX_HASHTAGS} is enough.")
        m = JOB_SEARCH.search(plain)
        if m and has_job and norm(head) not in ok_heads:
            shown = " ".join(m.group(0).split())
            problems.append(f'{head}: "{shown}" tells everyone the user is looking for work, and the profile has a current job. '
                            f'Ask whether the employer may see it. If yes, run again with --job-search-ok "{head}". If not, take it out. '
                            "If the sentence is about something else, reword it.")
    return problems, notes, sizes


def main(argv=None) -> int:
    utf8_console()
    parser = argparse.ArgumentParser(description="Check LinkedIn drafts: limits, facts, style. No network.")
    parser.add_argument("draft", type=Path)
    parser.add_argument("--profile", type=Path, required=True, help="profile JSON in the language of the draft")
    parser.add_argument("--facts", type=Path, action="append", default=[],
                        help="another file with the user's own facts, such as my/profile/stories.md (can be repeated)")
    parser.add_argument("--private", action="append", default=[], metavar="TEXT",
                        help='a number or name the user does not want public, such as "1.2" (can be repeated)')
    parser.add_argument("--job-search-ok", action="append", default=[], metavar="HEADING",
                        help='this heading, such as "Post: My next role", may say the user is looking for work: '
                             "they agreed that their employer may see it (can be repeated)")
    args = parser.parse_args(argv)
    for path in [args.draft, *args.facts]:
        if not path.is_file():
            print(f"check_linkedin: file not found: {path}")
            return 1
    facts = "\n".join(p.read_text(encoding="utf-8-sig") for p in args.facts)
    problems, notes, sizes = check(args.draft.read_text(encoding="utf-8-sig"), load_json(args.profile), facts,
                                    args.job_search_ok, args.private)
    for line in sizes:
        print("SIZE  " + line)
    for line in notes:
        print("NOTE  " + line)
    for line in problems:
        print("FAIL  " + line)
    print(f"check_linkedin: {'FAIL' if problems else 'PASS'} ({len(problems)} problem(s), {len(notes)} note(s))")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
