---
description: جهز سيرة ورسالة تغطية مخصصتين لوظيفة معينة (Tailored CV and cover letter for one job)
argument-hint: "<tracker id>"
---

# /tailor: tailored CV and cover letter for one job

Input: a tracker id ($ARGUMENTS) that has `my/jobs/<id>/posting.txt` and `score.md`. If the posting was not checked yet, run `/score` first. Read `knowledge/guides/cv.md`, `knowledge/guides/cover-letter.md` and `knowledge/guides/writing-style.md`.

## Step 1: choose languages
- Build only languages in `cv_languages` of `my/profile/settings.json` (ask and save it if missing).
- With one language, use it. If the posting is written in the other language, say so in one line and offer to add that profile with `/profile`.
- With both: English by default. Add Arabic when the posting itself is written in Arabic, the employer is a government or semi-government body, the posting asks for an Arabic CV or letter, or the user asks. A posting in English that only requires fluent Arabic gets English documents: the English CV already lists Arabic under languages.

## Step 2: tailored CV
1. Copy `my/profile/profile.<lang>.json` to `my/jobs/<id>/cv.<lang>.json` for each language from Step 1.
2. Edit only the copy:
   - `basics.label`: the posting's job title if it honestly fits, plus 2 or 3 matching skills.
   - `basics.summary`: 3 sentences aimed at this role, using the posting's words where they are true for the user.
   - Reorder highlights so the most relevant come first; drop irrelevant ones; reorder skills so the posting's keywords that the user really has come first.
   - `custom.cvStats` (designed CV): keep the cards that matter most for this posting, in the same words.
   - Never add a skill, tool, employer, title, date or number that is not in the profile or the user's own words. If the posting needs something the user lacks, leave it out and mention it in the letter only if there is an honest bridge (training in progress, a related task).
3. Fact gate: write `my/jobs/<id>/facts.md`, a list of every changed line next to the profile fact it comes from. If one has no source, remove it.
4. Build with the master check: `python tools/build_cv.py my/jobs/<id>/cv.<lang>.json --out my/jobs/<id>/cv-<lang>.pdf --master my/profile/profile.<lang>.json`. `--master` fails if the tailored CV has any number, employer, title, date or school that is not in the master profile. Fix until PASS; never loosen the master to make it pass.
5. The ATS PDF is for the portal upload. If the user will send the CV to a person (an e-mail, a LinkedIn message, a referral), also build the designed one with the same `--master` check: add `--style designed --theme <cv_theme>` and `--out my/jobs/<id>/cv-designed-<lang>.pdf`.

## Step 3: cover letter
1. Write `my/jobs/<id>/letter.<lang>.json` for each language from Step 1, in the format shown in `examples/sample-persona/job-001/`, with `"profile"` pointing to the tailored CV JSON. 150 to 350 words (about 250 is best), 3 or 4 paragraphs, following `knowledge/guides/cover-letter.md`. Address a named person only if the posting names one.
2. Company facts in the letter must come from the posting or a page you fetched and cite to the user (not in the letter). No invented praise.
3. Build: `python tools/build_letter.py my/jobs/<id>/letter.<lang>.json --out my/jobs/<id>/letter-<lang>.pdf`. Fix until PASS.

## Step 4: application form answers (if the user asks)
Draft short answers in `my/jobs/<id>/answers.md` for questions they paste (why this company, notice period, visa status, expected salary). For expected salary, never invent a number: point to `/offer` research and let the user decide; a range is safer than one number.

## Step 5: hand over
- Update the tracker: `python tools/tracker.py update <id> --status ready`.
- Tell the user, in Arabic, which files to upload and where, and a checklist: open each PDF and read it, check the employer's page is still open, apply on the employer's own site when possible, keep a copy of the posting.
- Remind them: you did not submit anything. When they apply, they tell you, and you run `python tools/tracker.py update <id> --status applied --date <YYYY-MM-DD>`.
