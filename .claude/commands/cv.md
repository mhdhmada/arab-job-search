---
description: اصنع سيرتك الذاتية بصيغة PDF، بالعربية أو الإنجليزية أو كليهما، بشكلين ATS ومصمم (Build your CV: ATS and designed, Arabic and/or English)
argument-hint: "[en | ar | both]"
---

# /cv: base CVs

Build the base CVs from the profile. Read `knowledge/guides/cv.md` before editing content.

## Step 1: languages and theme
- Languages: $ARGUMENTS (`en`, `ar` or `both`) if given, otherwise `cv_languages` in `my/profile/settings.json`. If neither exists, ask (Arabic, English or both) and save the answer as `cv_languages`.
- Check that `my/profile/profile.<lang>.json` exists for each chosen language. If not, send the user to `/profile`.
- Theme for the designed CV: `cv_theme` in `my/profile/settings.json`. If it is missing, ask once and save it: `emerald` (أخضر زمردي، الافتراضي), `plum` (بنفسجي برقوقي), or `graphite` (رمادي فحمي). The sample PDFs in `examples/sample-persona/output/` show the emerald theme; all three use the same layout.

## Step 2: content
Review the content against `knowledge/guides/cv.md` (length, order, bullets, numbers). Improve wording only with facts already in the profile. If a section is weak, ask the user for the missing fact instead of inventing it. If `custom.cvStats` is empty, offer to add up to 4 number cards from their existing highlights (see `/profile`).

## Step 3: build two styles for each chosen language
Count the years of professional experience from the work dates. Under 5 years, add `--max-pages 1` to every command.
- ATS: `python tools/build_cv.py my/profile/profile.<lang>.json --out my/cv/cv-<lang>.pdf`
- Designed: `python tools/build_cv.py my/profile/profile.<lang>.json --out my/cv/cv-designed-<lang>.pdf --style designed --theme <cv_theme>`

Each run validates the profile, prints to PDF with Edge or Chrome, fixes the Arabic text layer and runs the ATS text check (pypdf). Read the whole output. Each build also leaves an `.html` preview next to the PDF; it can be opened in a browser and otherwise ignored.

If a check FAILS, fix the cause in the profile (never edit or skip the check) and build again. Typical fixes: too many pages (shorten bullets, drop old or weak items: 1 page under 5 years of experience, 2 pages maximum), a dash or Arabic-Indic digit in the text, a missing date, a number card whose number is not in the summary or highlights.

## Step 4: tell the user, in Arabic
- Where the files are, and to open each one and read every line.
- Which one to use:
  - ATS CV (`cv-<lang>.pdf`): for online portals and application forms, where software reads the file first.
  - Designed CV (`cv-designed-<lang>.pdf`): for a person: an e-mail to a recruiter, a LinkedIn message, a referral, or printed for an interview. It passes the same text check, but some portals read one-column files more reliably, so upload the ATS one there.
  - Arabic or English: the language of the posting. Arabic for government and semi-government employers or when asked; English for most private-sector and international employers.
- The check result in one line (pages, all key words readable).
- They can change the theme any time: say the new one and you save it in `settings.json` and rebuild.

Ask them to confirm names, dates and numbers. Fix and rebuild until they are happy. Then suggest `/search`, or `/linkedin` first if they want their LinkedIn text to match the CV.
