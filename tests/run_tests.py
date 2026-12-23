#!/usr/bin/env python3
"""End-to-end tests on the fictional sample persona. Run: python tests/run_tests.py

Needs Python 3.10+, pypdf and Microsoft Edge or Google Chrome. Writes only to a
temporary folder (and never to my/). Uses no network.

Optional: with pypdfium2 installed (python -m pip install pypdfium2), the tests
also read the Arabic PDFs with PDFium, the PDF engine inside Chrome.
"""

from __future__ import annotations

import csv
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import build_cv  # noqa: E402
import build_letter  # noqa: E402
import check_linkedin  # noqa: E402
import check_pdf  # noqa: E402
import job_check  # noqa: E402
import pdf_text_fix  # noqa: E402
import tracker  # noqa: E402
from common import load_json  # noqa: E402

try:
    import pypdfium2
except ImportError:
    pypdfium2 = None

SAMPLE = ROOT / "examples" / "sample-persona"
FIX = ROOT / "tests" / "fixtures"
COUNTRIES = ["sa", "ae", "kw", "qa", "bh", "om", "eg", "jo", "lb", "iq", "ps", "sy", "ma", "dz", "tn", "ly", "mr"]
SECTIONS = ["## 1. ", "## 2. ", "## 3. ", "## 4. ", "## 5. ", "## 6. ", "## 7. ", "## المصادر"]
COMMANDS = ["start", "profile", "cv", "linkedin", "search", "score", "tailor", "track", "interview", "offer", "contract", "onboard"]


def quiet(fn, *args, **kwargs):
    buf = io.StringIO()
    with redirect_stdout(buf):
        result = fn(*args, **kwargs)
    return result, buf.getvalue()


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="ajs-test-"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)


class TestCV(Base):
    def test_cv_english(self):
        code, out = quiet(build_cv.build, SAMPLE / "profile.en.json", self.tmp / "cv-en.pdf")
        self.assertEqual(code, 0, out)
        ok, lines = check_pdf.check(self.tmp / "cv-en.pdf", load_json(SAMPLE / "profile.en.json"), 1)
        self.assertTrue(ok, lines)

    def test_cv_arabic(self):
        code, out = quiet(build_cv.build, SAMPLE / "profile.ar.json", self.tmp / "cv-ar.pdf")
        self.assertEqual(code, 0, out)
        text, pages, not_embedded, _ = check_pdf.extract(self.tmp / "cv-ar.pdf")
        self.assertEqual(pages, 1)
        self.assertEqual(not_embedded, [])
        self.assertIsNone(check_pdf.PRESENTATION.search(text), "presentation forms left in the text layer")
        for word in ["رنا", "حداد", "الخبرة", "العملية", "محللة", "بيانات", "شركة", "المثال", "للتجزئة", "الجنسية", "أردنية"]:
            self.assertIn(word, text)
        self.assertIn("rana.haddad@example.com", text)

    def test_validation_rejects_dash_and_digits(self):
        doc = load_json(SAMPLE / "profile.en.json")
        doc["basics"]["summary"] = "Analyst \u2014 6 years"
        doc["work"][0]["startDate"] = "March 2022"
        problems = build_cv.validate(doc)
        self.assertTrue(any("dash" in p for p in problems), problems)
        self.assertTrue(any("YYYY" in p for p in problems), problems)
        doc = load_json(SAMPLE / "profile.ar.json")
        doc["basics"]["summary"] = "خبرة \u0666 سنوات"
        self.assertTrue(any("Arabic-Indic" in p for p in build_cv.validate(doc)))

    def test_diacritics_removed(self):
        doc = load_json(SAMPLE / "profile.ar.json")
        doc["basics"]["summary"] = "م\u064Fحل\u0650\u0651لة بيانات في عم\u0651ان " + doc["basics"]["summary"]
        path = self.tmp / "diacritics.json"
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        code, out = quiet(build_cv.build, path, self.tmp / "diacritics.pdf")
        self.assertEqual(code, 0, out)
        self.assertIn("removed", out)
        self.assertIn("محللة", check_pdf.extract(self.tmp / "diacritics.pdf")[0])


class TestLetter(Base):
    def test_letters(self):
        for lang in ("en", "ar"):
            code, out = quiet(build_letter.build, SAMPLE / "job-001" / f"letter.{lang}.json", self.tmp / f"letter-{lang}.pdf")
            self.assertEqual(code, 0, out)
            self.assertIn("PASS", out)

    def test_letter_rejects_placeholder(self):
        letter = load_json(SAMPLE / "job-001" / "letter.en.json")
        letter["body"][0] = "I am applying for the [title] role."
        self.assertTrue(any("Placeholder" in p for p in build_letter.validate(letter)))


class TestPdfTextFix(unittest.TestCase):
    def test_cmap_roundtrip(self):
        cmap = ("1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n"
                "2 beginbfchar\n<0001> <FEB3>\n<0002> <0627>\nendbfchar\n"
                "1 beginbfrange\n<0003> <0004> <FEE0>\nendbfrange\n")
        mapping, width = pdf_text_fix.parse_cmap(cmap)
        self.assertEqual(width, 4)
        self.assertEqual(mapping["0001"], "\uFEB3")
        self.assertEqual(mapping["0004"], "\uFEE1")
        fixed = {k: pdf_text_fix.normalize_value(v) for k, v in mapping.items()}
        self.assertEqual(fixed["0001"], "س")
        self.assertEqual(fixed["0002"], "ا")
        self.assertEqual(fixed["0003"], "ل")
        rebuilt, _ = pdf_text_fix.parse_cmap(pdf_text_fix.build_cmap(fixed, "1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange"))
        self.assertEqual(rebuilt, fixed)


class TestChromeCopy(Base):
    """Arabic words must be copied in the right letter order from Chrome's PDF viewer (PDFium)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        doc = load_json(SAMPLE / "profile.ar.json")
        # A joined "الله" glyph holds four letters; "تقارير" and "فريق" once got a space inside.
        doc["basics"]["name"] = "عبدالله الشريف"
        doc["work"][0]["highlights"].append("نسقت مع فريق شركة الشرق على تقارير المبيعات والحمد لله.")
        profile = cls.tmp / "chrome.json"
        profile.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        letter = SAMPLE / "job-001" / "letter.ar.json"
        cls.built = [
            (cls.tmp / "ats.pdf", quiet(build_cv.build, profile, cls.tmp / "ats.pdf")[0], doc),
            (cls.tmp / "designed.pdf", quiet(build_cv.build, profile, cls.tmp / "designed.pdf", 2, False, None, "designed", "emerald")[0], doc),
            (cls.tmp / "letter.pdf", quiet(build_letter.build, letter, cls.tmp / "letter.pdf")[0], {"body": load_json(letter)["body"]}),
        ]

    def test_no_labels_left(self):
        for pdf, code, _ in self.built:
            self.assertEqual(code, 0, pdf.name)
            self.assertEqual(pdf_text_fix.count_arabic_labels(pdf), 0, pdf.name)

    @unittest.skipUnless(pypdfium2, "pypdfium2 is not installed: the PDFs were not read with Chrome's PDF engine")
    def test_words_in_pdfium(self):
        arabic = re.compile("[\u0621-\u064A]+")
        for pdf, _, doc in self.built:
            document = pypdfium2.PdfDocument(str(pdf))
            try:
                text = "\n".join(page.get_textpage().get_text_bounded() for page in document)
            finally:
                document.close()
            _, words = check_pdf.tokens_from_profile(build_cv.strip_diacritics(doc))
            wanted = {w for word in words for w in arabic.findall(word)}
            self.assertGreater(len(wanted), 60, pdf.name)
            self.assertEqual(sorted(wanted - set(arabic.findall(text))), [], pdf.name)

    def test_letters_joined_in_place(self):
        widths = {b"F1": ({1: 500.9, 2: 250.0}, 1000.0)}
        head = b"/F1 10 Tf\n1 0 0 -1 5 6 Tm\n"
        run = b"BT\n/ReversedChars BMC\n" + head + b"<0001> Tj\n6.009 0 Td <0002> Tj\n<0001> Tj\nEMC\nET\n"
        data, fonts = pdf_text_fix.join_letters(run, widths)
        # Second letter at 6.009 (a 1 pt gap after a 5 pt letter), third right behind it.
        self.assertEqual(data, b"BT\n/ReversedChars BMC\n" + head + b"[<0001> -100.9 <00020001>] TJ\nEMC\nET\n")
        self.assertEqual(fonts, {b"F1"})
        odd = run.replace(b"6.009 0 Td", b"6.009 3 Td")  # a run that moves up or down is left alone
        self.assertEqual(pdf_text_fix.join_letters(odd, widths), (odd, set()))

    def test_label_is_kept_when_it_adds_something(self):
        def label(text, code):
            return b"/Span<</ActualText <FEFF" + text.encode("utf-16-be").hex().upper().encode() + b"> >> BDC\n" + code + b"EMC\n"
        maps = {b"F1": ({"0001": "س", "0002": "الله"}, 4), b"F2": ({"0001": "م"}, 4)}
        same = label("س", b"/F1 14 Tf\n1 0 0 -1 5 6 Tm\n<0001> Tj\n")
        after = label("س", b"5.5 0 Td <0001> Tj\n")  # the font set inside the first label still counts
        kept = [label("م", b"<0001> Tj\n"), label("الله", b"<0002> Tj\n"), label("ن", b"<0009> Tj\n"),
                label("a", b"<0001> Tj\n")]
        data, removed = pdf_text_fix.drop_letter_labels(b"BT\n" + same + after + b"".join(kept) + b"ET\n", maps)
        self.assertEqual(removed, 2)
        self.assertEqual(data, b"BT\n/F1 14 Tf\n1 0 0 -1 5 6 Tm\n<0001> Tj\n5.5 0 Td <0001> Tj\n" + b"".join(kept) + b"ET\n")


class TestJobCheck(unittest.TestCase):
    profile = load_json(SAMPLE / "profile.en.json")

    def run_case(self, name, country):
        raw = (FIX / name).read_text(encoding="utf-8")
        report, _ = job_check.run(raw, country, self.profile, job_check.dt.date(2026, 12, 16), None)
        return report

    def test_sample_posting_go(self):
        raw = (SAMPLE / "job-001" / "posting.txt").read_text(encoding="utf-8")
        report, _ = job_check.run(raw, "SA", self.profile, job_check.dt.date(2026, 12, 16), None)
        self.assertEqual(report["overall"], "GO", report)
        self.assertEqual(report["freshness"]["age_days"], 3)

    def test_nationals_only(self):
        self.assertEqual(self.run_case("nationals_only_en.txt", "KW")["eligibility"]["verdict"], "FAIL")
        self.assertEqual(self.run_case("nationals_only_ar.txt", "SA")["overall"], "STOP")

    def test_national_of_that_country_passes(self):
        prof = json.loads(json.dumps(self.profile))
        prof["custom"]["citizenships"] = ["SA"]
        raw = (FIX / "nationals_only_ar.txt").read_text(encoding="utf-8")
        report, _ = job_check.run(raw, "SA", prof, job_check.dt.date(2026, 12, 16), None)
        self.assertNotEqual(report["eligibility"]["verdict"], "FAIL")

    def test_bank_name_is_not_nationals_only(self):
        self.assertEqual(self.run_case("national_bank_false_positive.txt", "SA")["eligibility"]["verdict"], "PASS")

    def test_visa_and_stale(self):
        report = self.run_case("visa_and_stale.txt", "AE")
        self.assertEqual(report["eligibility"]["verdict"], "FLAG")
        self.assertEqual(report["freshness"]["verdict"], "STALE")
        self.assertEqual(report["overall"], "CHECK")

    def test_scam(self):
        report = self.run_case("scam.txt", "REMOTE")
        self.assertEqual(report["overall"], "STOP")
        self.assertGreaterEqual(len(report["scam_signals"]), 2)

    def test_closed(self):
        self.assertEqual(self.run_case("closed.txt", "QA")["freshness"]["verdict"], "CLOSED")

    def test_injection_en_and_ar(self):
        report = self.run_case("injection.txt", "EG")
        self.assertTrue(report["integrity"]["instruction_like"])
        self.assertTrue(report["integrity"]["arabic_instruction_like"])
        self.assertEqual(report["overall"], "CHECK")
        self.assertEqual(report["freshness"]["age_days"], 2)

    def test_hidden_html(self):
        report = self.run_case("hidden.html", "JO")
        self.assertIn("hidden block", report["integrity"]["posting_guard"])
        self.assertEqual(report["freshness"]["age_days"], 6)


class TestLinkedIn(unittest.TestCase):
    def setUp(self):
        self.profile = load_json(SAMPLE / "profile.en.json")

    def problems(self, draft, facts="", ok=(), profile=None, private=()):
        return check_linkedin.check(draft, profile or self.profile, facts, ok, private)[0]

    def assertProblem(self, draft, part, **kw):
        found = self.problems(draft, **kw)
        self.assertTrue(any(part in p for p in found), f"{part!r} not in {found}")

    def test_samples_pass(self):
        files = sorted((SAMPLE / "linkedin").glob("*.md"))
        self.assertGreaterEqual(len(files), 3)
        for path in files:
            lang = path.stem.rsplit(".", 1)[-1]
            code, out = quiet(check_linkedin.main, [str(path), "--profile", str(SAMPLE / f"profile.{lang}.json")])
            self.assertEqual(code, 0, out)
            self.assertIn("0 note(s)", out)

    def test_limits(self):
        for head, limit in (("Headline", 220), ("About", 2600), ("Experience: Data Analyst | Example Retail Co.", 2000), ("Post: x", 3000)):
            self.assertEqual(self.problems(f"## {head}\n" + "a" * limit), [], head)
            self.assertProblem(f"## {head}\n" + "a" * (limit + 1), "1 over the limit")
        self.assertEqual(check_linkedin.length("a\U0001F600"), 3)
        many = json.loads(json.dumps(self.profile))
        many["skills"].append({"name": "x", "keywords": [f"skill{chr(97 + i // 26)}{chr(97 + i % 26)}" for i in range(101)]})
        self.assertProblem("## Skills\n" + "\n".join("- " + k for k in many["skills"][-1]["keywords"]), "101 skills", profile=many)

    def test_facts_only_from_the_user(self):
        self.assertProblem("## About\nI saved 250,000 USD.", "250000")
        self.assertEqual(self.problems("## About\nI saved 250,000 USD.", facts="- Result: saved 250000 USD"), [])
        self.assertProblem("## Post: x\nWe fixed 17 reports.", "17", facts="told on 2026-12-17")
        self.assertProblem("## Skills\n- SQL\n- Kubernetes", "Kubernetes")
        self.assertProblem("## Skills\n- managers", "managers")
        self.assertProblem("## Skills\n- R", '"R"', facts="R: the user does not use it")
        self.assertProblem("## Post: x\nI found stock worth 1.2 million JOD.", "does not want public", private=["1.2"])
        self.assertEqual(self.problems("## Post: x\nI found slow-moving stock.", private=["1.2", "Example Retail Co."]), [])
        self.assertProblem("## Skills\n- SQL\n- sql", "listed twice")
        self.assertProblem("## Experience: Head of Data | Sample Fintech Ltd.\nWork.", "exactly this title")

    def test_style(self):
        for text, part in (("Fast \u2014 and clear", "dash"), ("Done!", "exclamation"), ("Good \U0001F680", "emoji"),
                           ("**Bold**", "Markdown"), ("[add: result]", "placeholder"), ("\u0661\u0662 dashboards", "Arabic-Indic"),
                           ("Comment SQL below and I will send it", "bait"), ("Agree?", "bait"), ("اكتب كلمة تقرير وأرسله لك", "bait"),
                           ("منشن صديقك", "bait"), ("ما رأيكم؟", "bait"), ("تابعني للمزيد", "bait")):
            self.assertProblem("## Post: x\n" + text, part)
        for text in ("I write reports for managers.", "شاركت في تدريب المدراء.", "I wrote comments in the SQL code."):
            self.assertEqual(self.problems("## Post: x\n" + text), [], text)
        self.assertProblem("## Notes\nhello", "unknown heading")
        self.assertProblem("no headings", "No")
        self.assertProblem("## Post: x\nA\n## Post: x\nB", "more than once")
        self.assertProblem("## Post:\nA", "short name")
        _, notes, _ = check_linkedin.check("## Post: x\nPassionate analyst, rana.haddad@example.com", self.profile)
        self.assertEqual(len(notes), 2, notes)
        _, notes, _ = check_linkedin.check("Hi\n## Headline\nHead of AI", self.profile)
        for part in ("before the first heading", "no job title", "About: not in", "Data Analyst | Example Retail Co.: not in"):
            self.assertTrue(any(part in n for n in notes), (part, notes))

    def test_job_search_needs_a_yes(self):
        for text in ("Looking for a data role in Saudi Arabia.", "Open to work", "Exploring new opportunities in Riyadh",
                     "Ready to relocate to Riyadh", "I am on the job market", "Looking for my next challenge",
                     "Interested in roles in Saudi Arabia", "Open for new opportunities", "Looking for a new\nrole",
                     "أبحث عن وظيفة في تحليل البيانات", "أنا أبحث حاليا وبجدية عن فرصة في الرياض", "أرغب في الانتقال إلى الرياض",
                     "هدفي القادم وظيفة في الرياض", "جاهزة للانتقال إلى الرياض", "أتطلع إلى فرصة جديدة",
                     "مهتمة بوظائف في السعودية", "متاحة لبدء العمل بعد شهر"):
            draft = "## About\n" + text
            self.assertProblem(draft, "looking for work")
            self.assertEqual(self.problems(draft, ok=["About"]), [], text)
            self.assertProblem(draft, "looking for work", ok=["Post: x"])
        for text in ("I was looking for a pattern in the sales data.", "I was looking for a way to make the report work faster.",
                     "The script is looking for errors in work orders.", "كنت أبحث عن خطأ في عمل المعادلة.", "كنت أبحث عن دور كل عمود."):
            self.assertEqual(self.problems("## Post: x\n" + text), [], text)
        present = json.loads(json.dumps(self.profile))
        present["work"][0]["endDate"] = "Present"
        self.assertProblem("## About\nOpen to work", "looking for work", profile=present)
        free = json.loads(json.dumps(self.profile))
        free["work"][0]["endDate"] = "2026-10"
        self.assertEqual(self.problems("## About\nOpen to work", profile=free), [])

    def test_no_network_and_rule_kept(self):
        code = (TOOLS / "check_linkedin.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^\s*(?:import|from) (?:urllib|http|socket|requests|subprocess|webbrowser)", code, re.M))
        text = (ROOT / ".claude" / "commands" / "linkedin.md").read_text(encoding="utf-8")
        self.assertIn("You never open, fetch, log in to, search or post on linkedin.com", text)


class TestTracker(Base):
    def test_flow(self):
        f = str(self.tmp / "tracker.csv")
        quiet(tracker.main, ["--file", f, "add", "--company", "Example Payments Co.", "--role", "Senior Data Analyst",
                             "--country", "sa", "--status", "checked", "--score", "81", "--date", "2026-11-01"])
        _, dup = quiet(tracker.main, ["--file", f, "add", "--company", "example payments co.", "--role", "senior data analyst", "--country", "SA"])
        self.assertIn("Already tracked", dup)
        quiet(tracker.main, ["--file", f, "add", "--company", "=HYPERLINK(\"x\")", "--role", "Analyst", "--country", "AE"])
        quiet(tracker.main, ["--file", f, "update", "001", "--status", "applied", "--date", "2026-12-01"])
        _, due = quiet(tracker.main, ["--file", f, "due", "--today", "2026-12-09"])
        self.assertIn("follow-up 1", due)
        quiet(tracker.main, ["--file", f, "update", "1", "--followup", "--date", "2026-12-09"])
        _, due = quiet(tracker.main, ["--file", f, "due", "--today", "2026-12-12"])
        self.assertIn("Nothing due", due)
        _, due = quiet(tracker.main, ["--file", f, "due", "--today", "2026-12-16"])
        self.assertIn("follow-up 2", due)
        with open(f, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(rows[0]["country"], "SA")
        self.assertEqual(rows[0]["applied_date"], "2026-12-01")
        self.assertTrue(rows[1]["company"].startswith("'="), "formula injection not neutralized")


class TestImport(Base):
    def test_docx_and_pdf(self):
        docx = self.tmp / "cv.docx"
        xml = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
               'wordprocessingml/2006/main"><w:body>' + "".join(
                   f"<w:p><w:r><w:t>{t}</w:t></w:r></w:p>" for t in
                   ["Rana Haddad", "Senior Data Analyst at Sample Fintech Ltd.", "محللة بيانات أولى",
                    "Built 12 Power BI dashboards used weekly by 40 managers across payments and risk teams."] * 3) +
               "</w:body></w:document>")
        with zipfile.ZipFile(docx, "w") as zf:
            zf.writestr("word/document.xml", xml)
        import import_cv
        out = self.tmp / "docx.txt"
        code, log = quiet(import_cv.main, [str(docx), "--out", str(out)])
        self.assertEqual(code, 0, log)
        self.assertIn("محللة بيانات أولى", out.read_text(encoding="utf-8"))
        pdf = self.tmp / "cv.pdf"
        quiet(build_cv.build, SAMPLE / "profile.ar.json", pdf)
        out2 = self.tmp / "pdf.txt"
        code, log = quiet(import_cv.main, [str(pdf), "--out", str(out2)])
        self.assertEqual(code, 0, log)
        self.assertIn("شركة العينة للتقنية المالية", out2.read_text(encoding="utf-8"))


class TestRepoContent(unittest.TestCase):
    def test_country_guides(self):
        for code in COUNTRIES + ["remote"]:
            path = ROOT / "knowledge" / "countries" / f"{code}.md"
            self.assertTrue(path.is_file(), path)
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\ncode: " + code), f"{code}: front matter")
            self.assertIn("ليست استشارة قانونية", text, f"{code}: disclaimer")
            if code != "remote":
                for heading in SECTIONS:
                    self.assertIn(heading, text, f"{code}: missing {heading}")
            self.assertGreaterEqual(len(re.findall(r"https?://", text)), 5, f"{code}: too few sources")
            self.assertIsNone(re.search("[\u2013\u2014]", text), f"{code}: dash")
            self.assertIsNone(re.search("[\u0660-\u0669]", text), f"{code}: Arabic-Indic digits")

    def test_commands_reference_real_files(self):
        for name in COMMANDS:
            path = ROOT / ".claude" / "commands" / f"{name}.md"
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\ndescription: "), name)
            for tool in re.findall(r"tools/([a-z_]+\.py)", text):
                self.assertTrue((TOOLS / tool).is_file(), f"{name} uses missing tools/{tool}")
            for guide in re.findall(r"knowledge/guides/([a-z-]+\.md)", text):
                self.assertTrue((ROOT / "knowledge" / "guides" / guide).is_file(), f"{name} uses missing {guide}")

    def test_command_list_is_complete(self):
        files = sorted(p.stem for p in (ROOT / ".claude" / "commands").glob("*.md"))
        self.assertEqual(files, sorted(COMMANDS))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"## الرحلة في {len(COMMANDS)} أمرا", readme)
        self.assertEqual(re.findall(r"^\| `/([a-z]+)` \|", readme, re.M), COMMANDS)
        claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        for name in COMMANDS:
            self.assertIn(f"`/{name}`", claude)

    def test_settings_json(self):
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        deny = settings["permissions"]["deny"]
        self.assertIn("WebFetch(domain:linkedin.com)", deny)
        self.assertIn("WebFetch(domain:bayt.com)", deny)
        self.assertIn("WebFetch(domain:gulftalent.com)", deny)

    def test_gitignore_protects_private_data(self):
        text = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for line in ("my/", "*.pdf", ".env"):
            self.assertIn(line, text.splitlines())

    def test_vendored_guard_unchanged(self):
        import hashlib
        # Hash with LF line endings, so a Windows checkout, a ZIP download and a Mac all agree.
        data = (TOOLS / "posting_guard.py").read_bytes().replace(b"\r\n", b"\n")
        digest = hashlib.sha256(data).hexdigest()
        self.assertEqual(digest[:20], "369b1b1b9b8d1e227e9d", "tools/posting_guard.py differs from upstream")

    def test_scan_repo(self):
        res = subprocess.run([sys.executable, str(TOOLS / "scan_repo.py")], capture_output=True, text=True,
                             encoding="utf-8", cwd=ROOT)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)


class TestFetchPage(Base):
    def run_fetch(self, url, out=None):
        import fetch_page
        return quiet(fetch_page.main, [url, "--out", str(out or self.tmp / "fetch")])

    def test_refusals(self):
        for url in ("https://www.linkedin.com/jobs/view/1", "https://sa.indeed.com/viewjob?jk=1",
                    "https://www.bayt.com/en/job/1", "ftp://example.com/x", "http://localhost:8000/x",
                    "http://127.0.0.1/x", "https://user:pw@example.com/"):
            code, out = self.run_fetch(url)
            self.assertEqual(code, 1, url)
            self.assertIn("REFUSED", out)

    def test_output_must_be_private(self):
        code, out = self.run_fetch("https://example.com/", ROOT / "knowledge")
        self.assertEqual(code, 1)
        self.assertIn("--out must be inside", out)

    def test_personal_data_never_in_url(self):
        import fetch_page
        saved = fetch_page.PRIVATE
        try:
            fetch_page.PRIVATE = self.tmp / "my"
            (self.tmp / "my" / "profile").mkdir(parents=True)
            shutil.copy(SAMPLE / "profile.en.json", self.tmp / "my" / "profile" / "profile.en.json")
            for url in ("https://example.com/?q=rana.haddad%40example.com", "https://example.com/?who=Rana+Haddad"):
                with self.assertRaises(fetch_page.Refused):
                    fetch_page.check_url(url)
        finally:
            fetch_page.PRIVATE = saved

    def test_json_and_challenge(self):
        import fetch_page
        page = fetch_page.json_to_html({"title": "Data Analyst", "content": "&lt;p style=&quot;display:none&quot;&gt;secret&lt;/p&gt;"})
        self.assertIn('<p style="display:none">secret</p>', page)
        self.assertTrue(fetch_page.looks_like_challenge(403, {"Server": "cloudflare"}, b"<title>Just a moment...</title>"))
        self.assertFalse(fetch_page.looks_like_challenge(200, {}, b"<h1>Data Analyst</h1>"))


class TestDates(unittest.TestCase):
    def check(self, raw):
        report, _ = job_check.run(raw, "SA", None, job_check.dt.date(2026, 12, 17), None)
        return report["freshness"]

    def test_released_and_page_data(self):
        self.assertEqual(self.check("Data Analyst\nReleased date: 2026-12-16\n")["posted_date"], "2026-12-16")
        ld = '<script type="application/ld+json">{"datePosted": "2026-12-10T08:00:00Z"}</script><h1>Data Analyst</h1>'
        self.assertEqual(self.check(ld)["age_days"], 7)
        both = "<div>updated_at: 2026-12-01</div><div>first_published: 2026-10-20</div><p>Data Analyst</p>"
        self.assertEqual(self.check(both)["posted_date"], "2026-10-20")
        self.assertEqual(self.check("Data Analyst. Posted 3 days ago")["posted_date"], "2026-12-14")


class TestFixes(Base):
    def test_tracker_edit_and_future_date(self):
        f = str(self.tmp / "t.csv")
        quiet(tracker.main, ["--file", f, "add", "--company", "Wrong Co", "--role", "Analyst", "--country", "AE", "--date", "2026-12-10"])
        quiet(tracker.main, ["--file", f, "update", "1", "--company", "Example Co.", "--role", "Data Analyst"])
        _, out = quiet(tracker.main, ["--file", f, "update", "1", "--status", "applied", "--date", "2026-12-05"])
        self.assertIn("found date moved", out)
        with self.assertRaises(SystemExit):
            quiet(tracker.main, ["--file", f, "update", "1", "--date", "2999-01-01", "--notes", "x"])
        with open(f, encoding="utf-8-sig", newline="") as fh:
            row = next(csv.DictReader(fh))
        self.assertEqual((row["company"], row["role"], row["found_date"]), ("Example Co.", "Data Analyst", "2026-12-05"))

    def test_cvdetails_validated(self):
        doc = load_json(SAMPLE / "profile.en.json")
        doc["custom"]["cvDetails"][0]["value"] = "Jordanian \u2013 resident"
        self.assertTrue(any("dash" in p for p in build_cv.validate(doc)))

    def test_fact_gate(self):
        master = load_json(SAMPLE / "profile.en.json")
        self.assertEqual(build_cv.fact_gate(master, master), [])
        doc = json.loads(json.dumps(master))
        doc["work"][0]["highlights"].append("Saved 250,000 USD in costs.")
        doc["work"][1]["position"] = "Head of Data"
        problems = build_cv.fact_gate(doc, master)
        self.assertTrue(any("250,000" in p for p in problems), problems)
        self.assertTrue(any("Head of Data" in p for p in problems), problems)

    def test_no_latin_ligatures_and_arabic_isolation(self):
        code, out = quiet(build_cv.build, SAMPLE / "profile.en.json", self.tmp / "en.pdf")
        self.assertEqual(code, 0, out)
        from pypdf import PdfReader
        raw = "".join(page.extract_text() for page in PdfReader(str(self.tmp / "en.pdf")).pages)
        self.assertIsNone(check_pdf.LIGATURES.search(raw), "ligature characters in the English CV text")
        self.assertIn("Certified", raw)
        doc = load_json(SAMPLE / "profile.ar.json")
        doc["work"][0]["name"] = "Sample Fintech Ltd."
        path = self.tmp / "ar-latin.json"
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        code, out = quiet(build_cv.build, path, self.tmp / "ar.pdf", 2, True)
        self.assertEqual(code, 0, out)
        page = (self.tmp / "ar.html").read_text(encoding="utf-8")
        self.assertIn("<bdi>Sample Fintech Ltd.</bdi>", page)
        self.assertIn("<bdi>Python</bdi>", page)

    def test_letter_word_limit(self):
        letter = load_json(SAMPLE / "job-001" / "letter.en.json")
        letter["body"] = ["word " * 410]
        self.assertTrue(any("400 words" in p for p in build_letter.validate(letter)))


def tiny_png() -> bytes:
    """A valid 2x2 PNG, written by hand so the tests need no image library."""
    import struct
    import zlib
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\x80\x80\x80" * 2 for _ in range(2))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class TestDesignedCV(Base):
    def test_themes_and_languages(self):
        from cv_designed import THEMES
        self.assertEqual(THEMES, ("emerald", "plum", "graphite"))
        for lang in ("en", "ar"):
            for theme in THEMES:
                out = self.tmp / f"designed-{theme}-{lang}.pdf"
                code, log = quiet(build_cv.build, SAMPLE / f"profile.{lang}.json", out, 1, False, None, "designed", theme)
                self.assertEqual(code, 0, log)
                self.assertIn("check_pdf: PASS", log)
                text, pages, not_embedded, type3 = check_pdf.extract(out)
                self.assertEqual((pages, not_embedded, type3), (1, [], []), f"{theme} {lang}")
                heads = check_pdf.HEADINGS[lang]
                found = [text.find(h) for h in heads if text.find(h) >= 0]
                self.assertEqual(found, sorted(found), f"{theme} {lang}: headings out of order")
                self.assertGreaterEqual(len(found), 8)
                page = out.with_suffix(".html").read_text(encoding="utf-8")
                self.assertIn(f'data-theme="{theme}"', page)
                rules = re.sub(r"/\*.*?\*/", "", page, flags=re.S)
                self.assertIsNone(re.search(r"position\s*:\s*(relative|absolute|fixed)", rules))
                if lang == "ar":
                    self.assertIn('<span dir="auto"><bdi>Python (pandas)</bdi></span>', page)
                    self.assertIn('<div class="mono">ر ح</div>', page)
                else:
                    self.assertIn('<div class="mono">RH</div>', page)
                self.assertIn('<div class="stats">', page)

    def test_no_stats_no_cards(self):
        doc = load_json(SAMPLE / "profile.en.json")
        del doc["custom"]["cvStats"]
        path = self.tmp / "nostats.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        code, log = quiet(build_cv.build, path, self.tmp / "nostats.pdf", 1, True, None, "designed", "emerald")
        self.assertEqual(code, 0, log)
        self.assertNotIn('class="stats"', (self.tmp / "nostats.html").read_text(encoding="utf-8"))

    def test_stats_gate(self):
        doc = load_json(SAMPLE / "profile.en.json")
        self.assertEqual(build_cv.stats_problems(doc), [])
        doc["custom"]["cvStats"][1] = {"value": "250,000", "label": "users reached"}
        doc["custom"]["cvStats"][2] = {"value": "Top performer", "label": "award"}
        problems = build_cv.stats_problems(doc)
        self.assertTrue(any("250,000" in p for p in problems), problems)
        self.assertTrue(any("Top performer" in p for p in problems), problems)
        doc["custom"]["cvStats"] = [{"value": "12", "label": "x"}] * 5
        self.assertTrue(build_cv.stats_problems(doc))
        master = load_json(SAMPLE / "profile.en.json")
        tailored = json.loads(json.dumps(master))
        tailored["custom"]["cvStats"][0]["label"] = "used by 300 managers"
        self.assertTrue(any("300" in p for p in build_cv.fact_gate(tailored, master)))

    def test_photo(self):
        private = self.tmp / "my"
        (private / "profile").mkdir(parents=True, exist_ok=True)
        photo = private / "profile" / "photo.png"
        photo.write_bytes(tiny_png())
        uri, note = build_cv.photo_data_uri(str(photo), private)
        self.assertTrue(uri.startswith("data:image/png;base64,"), note)
        for bad in ("https://example.com/me.jpg", str(SAMPLE / "profile.en.json"), str(private / "profile" / "none.png")):
            uri, note = build_cv.photo_data_uri(bad, private)
            self.assertIsNone(uri)
            self.assertIn("photo skipped", note)
        doc = load_json(SAMPLE / "profile.ar.json")
        doc["basics"]["image"] = str(photo)
        path = self.tmp / "photo.json"
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        saved = build_cv.PRIVATE
        try:
            build_cv.PRIVATE = private
            code, log = quiet(build_cv.build, path, self.tmp / "photo.pdf", 1, False, None, "designed", "graphite")
        finally:
            build_cv.PRIVATE = saved
        self.assertEqual(code, 0, log)
        self.assertIn('<div class="photo"><img src="data:image/png;base64,', (self.tmp / "photo.html").read_text(encoding="utf-8"))

    def test_brackets_stay_with_latin(self):
        from common import isolate_latin
        out = isolate_latin("<p>SQL، Python (pandas)، Excel، منصة قوى (Qiwa)</p>")
        self.assertIn("<bdi>Python (pandas)</bdi>", out)
        self.assertIn("(<bdi>Qiwa</bdi>)", out)
        code, log = quiet(build_cv.build, SAMPLE / "profile.ar.json", self.tmp / "ats-ar.pdf", 2, True)
        self.assertEqual(code, 0, log)
        self.assertIn("<bdi>Python (pandas)</bdi>", (self.tmp / "ats-ar.html").read_text(encoding="utf-8"))

    def test_type3_fonts_fail(self):
        from pypdf import PdfWriter
        from pypdf.generic import DictionaryObject, NameObject
        writer = PdfWriter()
        page = writer.add_blank_page(200, 200)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type3")})
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        path = self.tmp / "type3.pdf"
        with open(path, "wb") as fh:
            writer.write(fh)
        self.assertEqual(len(check_pdf.extract(path)[3]), 1)
        ok, lines = check_pdf.check(path, None, 2, lang="en")
        self.assertFalse(ok)
        self.assertTrue(any("Type3" in line for line in lines))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    unittest.main(verbosity=2)
