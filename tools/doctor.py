#!/usr/bin/env python3
"""Check that this computer is ready: Python, pypdf, a browser for PDFs, git, privacy.

It renders a tiny English and Arabic test page to PDF in a temporary folder
and reads the text back. Nothing is sent anywhere.

Usage:  python tools/doctor.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PRIVATE, ROOT, page_html, utf8_console  # noqa: E402

OK, WARN, FAIL = "OK  ", "WARN", "FAIL"


def line(status: str, en: str, ar: str) -> None:
    print(f"[{status}] {en}")
    print(f"       {ar}")


def main() -> int:
    utf8_console()
    failures = 0
    v = sys.version_info
    if v >= (3, 10):
        line(OK, f"Python {v.major}.{v.minor}.{v.micro}", "بايثون مثبت")
    else:
        line(FAIL, f"Python {v.major}.{v.minor} is too old; install 3.10 or newer", "نسخة بايثون قديمة، ثبت 3.10 أو أحدث")
        failures += 1

    try:
        import pypdf
        major_minor = tuple(int(x) for x in pypdf.__version__.split(".")[:2])
        if major_minor >= (6, 0):
            line(OK, f"pypdf {pypdf.__version__}", "مكتبة pypdf مثبتة")
        else:
            line(WARN, f"pypdf {pypdf.__version__} is old; run: python -m pip install --upgrade pypdf",
                 "نسخة pypdf قديمة، حدثها بالأمر المكتوب")
    except ImportError:
        line(FAIL, "pypdf missing; run: python -m pip install pypdf", "مكتبة pypdf غير مثبتة، ثبتها بالأمر المكتوب")
        failures += 1
        pypdf = None

    from render_pdf import find_browser, render
    browser = find_browser()
    if browser:
        line(OK, f"Browser for PDFs: {browser}", "المتصفح الذي يطبع ملفات PDF موجود")
    else:
        line(FAIL, "No Microsoft Edge or Google Chrome found", "لا يوجد Edge أو Chrome، ثبت أحدهما")
        failures += 1

    if browser and pypdf:
        from pdf_text_fix import fix_pdf
        from check_pdf import extract
        tmp = Path(tempfile.mkdtemp(prefix="ajs-doctor-"))
        try:
            results = []
            for lang, text in (("en", "Doctor test page. Data Analyst, Riyadh, 2026."),
                               ("ar", "صفحة اختبار. محللة بيانات في الرياض سنة 2026.")):
                body = "<h1>Test</h1>" + f"<p>{text}</p>" * 12
                html = tmp / f"t-{lang}.html"
                html.write_text(page_html(lang, "test", body, "cv.css"), encoding="utf-8")
                pdf = render(html, tmp / f"t-{lang}.pdf")
                fix_pdf(pdf)
                got = extract(pdf)[0]
                results.append(all(w in got for w in text.replace(".", " ").replace(",", " ").split()))
            if all(results):
                line(OK, "English and Arabic test PDFs print and read back correctly", "طباعة PDF بالعربية والإنجليزية تعمل وتقرأ بشكل صحيح")
            else:
                line(FAIL, "Test PDF text did not read back correctly", "نص ملف الاختبار لم يقرأ بشكل صحيح")
                failures += 1
        except RuntimeError as exc:
            line(FAIL, f"PDF printing failed: {exc}", "فشلت طباعة PDF")
            failures += 1
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    git = shutil.which("git")
    if git:
        line(OK, "git found", "git موجود")
        try:
            inside = subprocess.run([git, "rev-parse", "--is-inside-work-tree"], cwd=ROOT,
                                    capture_output=True, text=True, timeout=20).stdout.strip() == "true"
            if inside:
                probe = "my/profile/profile.en.json"
                ignored = subprocess.run([git, "check-ignore", "-q", probe], cwd=ROOT, timeout=20).returncode == 0
                if ignored:
                    line(OK, "my/ is ignored by git: your personal files stay out of commits",
                         "مجلد my مستثنى من git: ملفاتك الشخصية لن ترفع")
                else:
                    line(FAIL, "my/ is NOT ignored by git. Restore the .gitignore file before you commit anything.",
                         "مجلد my غير مستثنى من git. أعد ملف .gitignore قبل أي commit")
                    failures += 1
                tracked = subprocess.run([git, "ls-files", "my"], cwd=ROOT, capture_output=True, text=True,
                                         timeout=20).stdout.strip()
                if tracked:
                    line(FAIL, "Some files in my/ are tracked by git: " + tracked.replace("\n", ", "),
                         "بعض ملفاتك الشخصية داخل git، احذفها من التتبع قبل أي رفع")
                    failures += 1
        except (OSError, subprocess.SubprocessError):
            pass
    else:
        line(WARN, "git not found (only needed to download updates)", "git غير موجود، تحتاجه فقط للتحديثات")

    if PRIVATE.exists():
        line(OK, f"Private folder: {PRIVATE}", "مجلدك الخاص موجود")
    else:
        line(OK, "Private folder my/ will be created on first use", "سينشأ مجلدك الخاص my عند أول استخدام")

    print()
    if failures:
        print(f"doctor: {failures} problem(s). Fix the FAIL lines above, then run this again.")
        print("        يوجد خلل، أصلح السطور المكتوب عليها FAIL ثم أعد التشغيل")
        return 1
    print("doctor: ready. Open this folder in Claude Code and type /start")
    print("        جاهز. افتح المجلد في Claude Code واكتب /start")
    return 0


if __name__ == "__main__":
    sys.exit(main())
