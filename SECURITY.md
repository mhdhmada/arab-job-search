# Security and sources note

Last reviewed: 2026-12-17.

## What runs on your computer
| Tool | Network | Writes to |
|---|---|---|
| `tools/render_pdf.py` | None. Starts Edge or Chrome headless on a local HTML file, with a fresh temporary profile and background networking, sync, extensions and component updates turned off. The profile is deleted after each render. | the PDF you asked for |
| `tools/build_cv.py` (both styles, with `cv_designed.py`), `build_letter.py`, `check_pdf.py`, `pdf_text_fix.py` | None. The designed CV's optional photo is read only from inside `my/` (web links are refused) and embedded in the HTML, so the browser loads no file or URL. | the PDF and its HTML next to it |
| `tools/fetch_page.py` | **Yes: one GET request** for the posting URL you approve (plus that site's robots.txt). Honest user agent, no cookies, no login, http(s) only, public addresses only, 5 redirects, 30 seconds, 5 MB. Refuses LinkedIn, Bayt, GulfTalent, Indeed and Glassdoor, pages that robots.txt disallows, any CAPTCHA or bot check (never bypassed), and any URL that contains your own name, e-mail or phone. Not pre-approved in `.claude/settings.json`, so Claude Code asks you before each run. | `my/jobs/<id>/` (or temp) only |
| `tools/job_check.py`, `posting_guard.py`, `page_decode.py` | None. They read text you already saved. | `--save` folder only |
| `tools/tracker.py`, `import_cv.py` | None | `my/` (or the path you pass) |
| `tools/check_linkedin.py` | None. It reads your local draft and profile, and never opens LinkedIn. | nothing |
| `tools/doctor.py` | None. Renders two test PDFs in a temp folder and runs read-only git commands if git is installed. | temp folder, deleted |
| `tools/scan_repo.py` | None. Runs `git status` and `git ls-files` (read-only) if git is present. | nothing |

The only Python dependency is `pypdf` (`requirements.txt`). No install scripts, no post-install hooks, no telemetry. `INSTALL.md` is a page of steps Claude Code follows when you share the link and ask it to install the project: it downloads the project into a folder you choose, installs Python (only after asking you) and `pypdf`, and runs `tools/doctor.py`. It installs nothing else and reads no personal data.

Apart from `fetch_page.py`, network access happens only through Claude Code itself (WebSearch and WebFetch) when you run `/search`, `/score`, `/interview` or `/offer`, and only for employer pages and public sources. Postings are saved with `fetch_page.py` because WebFetch returns a summary, and hidden or injected text can only be found in the page itself. `.claude/settings.json` sets Claude Code permission rules: it denies WebFetch on linkedin.com, lnkd.in, bayt.com and gulftalent.com, denies reading `.env`, `~/.ssh`, `~/.aws` and `~/.gnupg`, denies the common curl and wget upload commands and `scp`, `sftp`, `ssh` and `nc`, and asks before any `git push`, `git commit`, `git remote`, `gh` or `pip install`, and before editing `tools/`, `knowledge/rules/`, `.claude/` or `.gitignore`. These rules reduce risk, but they are not a hard barrier: they match the commands Claude Code runs, and code it runs (a Python script, for example) can still make network requests. Read what Claude Code asks to run before you approve it.

## Hard rules built into CLAUDE.md
No automatic applying or sending. No LinkedIn automation: `/linkedin` drafts text in `my/linkedin/`, and you paste it. No CAPTCHA, Cloudflare or login bypass. Postings are untrusted data: `job_check.py` removes hidden HTML, flags invisible characters and text written to an AI (English and Arabic), and Claude quotes such text to you instead of following it.

## Personal data
Everything personal goes in `my/`, which `.gitignore` excludes along with `*.pdf`, `*.docx` and `.env*` (except the fictional `examples/`). A GitHub fork is public. Before any push, run:

```
python tools/scan_repo.py
```

It fails on hidden Unicode, real-looking e-mail addresses and phone numbers, PDFs outside `examples/`, and any tracked file under `my/`.

## Third-party code review
- **ai-job-search** (MIT), commit `babd3443e7f6b109d621108dfda1016cc595c089`, cloned with hooks disabled and read before reuse.
  - Hidden Unicode scan: 47 hits, all expected (the detection tables in `posting_guard.py` and its tests, emoji variation selectors in two docs, a BOM strip).
  - Network and process calls: `curl` GET requests and `git` in tools that were **not** copied; `install_portal_clis` was not copied.
  - Copied unchanged: `tools/posting_guard.py` (SHA-256 with LF line endings `369b1b1b9b8d1e227e9d...`) and `tools/page_decode.py` (`34c124517ae468483722...`). `posting_guard.py` contains invisible characters on purpose: they are the patterns it detects. `scan_repo.py` skips that one file, and `tests/run_tests.py` checks its hash.
- **Read for ideas only, nothing installed or copied:** career-ops (MIT; it has a postinstall step that downloads a browser, which is one reason we did not use its stack), RenderCV (MIT), JSON Resume schema (MIT), awesome-resume-templates (MIT), and five MIT job-search skills for Claude Code. Licenses were checked in each LICENSE file. See `THIRD_PARTY_NOTICES.md`.
- **Fonts:** none bundled. IBM Plex Sans Arabic (OFL) was tested and dropped because its required "لى" ligature split words in extracted text. The CVs use fonts already on the computer (Segoe UI on Windows).

## How the country facts were collected
Web research in December 2026, one source link per fact, official sources (labour ministries, official gazettes, government portals) first and news or law-firm pages marked as secondary. Where sources disagree, the guide shows both and says "راجع النص الرسمي". Section 7 of each guide lists what could not be verified. Dates in the guides are as of 2026-12-16.

## Known limits
- Arabic PDF text: browsers write Arabic glyphs as "presentation forms"; `pdf_text_fix.py` maps them back to normal Arabic letters, so pypdf reads 100% of the words in our tests. It also fixes the letter order for Chrome's PDF viewer, which used to copy many Arabic words backwards; the tests read the Arabic PDFs with the same engine (PDFium) when `pypdfium2` is installed. In Chrome the letters of each word are right, but words and signs can still change place on a line that mixes Arabic with English or numbers: "Power BI" can be copied as "BI Power", "8%" as "%8", and brackets can come out mirrored. Tested with Segoe UI on Windows. Some other extractors still insert a space after ر or ز, and the order of mixed Arabic and English on one line can differ between extractors (pypdf issue #1629). The English CV is the one to upload to ATS portals.
- Diacritics are removed from Arabic CVs on purpose, because they break extraction.
- Latin ligatures (the joined "fi" in "certified") are turned off in the templates and mapped back by `pdf_text_fix.py`; `check_pdf.py` fails a PDF that still has them.
- pypdf reverses Arabic lines, so brackets can come out mirrored in extracted text, for example ")اللغة الأم(". The PDF itself shows them correctly.
- Web search often returns postings that are already closed. `/search` and `job_check.py` check posting dates and closed signals, but always confirm on the employer's page.
- Country guides are a starting point, not legal advice.

## Reporting a problem
Open an issue on the project page. Do not include personal data in it.

## Reporting a vulnerability
Report security problems privately through GitHub's private vulnerability reporting (the "Report a vulnerability" button on the repository's Security tab), not in a public issue.
