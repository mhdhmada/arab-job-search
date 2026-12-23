---
description: ابدأ هنا. إعداد أول مرة وخريطة الرحلة (Start here: first-time setup)
---

# /start: first-time setup

Goal: check the computer, learn the user's situation in a few questions, create the private folder, and send them to the next step. Speak Arabic unless the user writes in English. Keep each message short.

## Step 1: welcome and privacy (one short message)
Explain in 4 or 5 lines:
- what this system does: from no CV to a signed contract, step by step;
- it never applies or sends anything for them, and it never logs in to LinkedIn or posts there (`/linkedin` only drafts text that they paste);
- everything personal is saved only on their computer, in the `my/` folder, which git ignores;
- if they put this project on GitHub, a fork is public: never commit `my/`, and run `python tools/scan_repo.py` before any push;
- it is not legal advice.

## Step 2: check the computer
Run `python tools/doctor.py` (if `python` is not found, try `py`). If there is a FAIL line, explain the fix in simple Arabic using `docs/install-ar.md`, and stop until it passes.

## Step 3: a few questions (ask them together in one message, numbered)
1. Which country do you live in now, and what is your current status there (citizen, resident with a work permit, visitor, student)?
2. Your citizenship or citizenships.
3. Where do you want to work? (any of: Saudi Arabia, UAE, Kuwait, Qatar, Bahrain, Oman, Egypt, Jordan, Lebanon, Iraq, Palestine, Syria, Morocco, Algeria, Tunisia, Libya, Mauritania, remote). Up to 3 is best.
4. What kind of job are you looking for (titles or field), and your level (new graduate, junior, mid, senior, manager)?
5. Do you have a CV file, a LinkedIn profile, both, or nothing yet?
6. Do you need the employer to sponsor your visa in the target countries? If unsure, say "not sure" (we will assume yes, the safe choice).
7. Which language do you want for your CV and cover letters: Arabic, English, or both? (A short hint: English suits most private-sector and international employers and online portals; Arabic suits government and semi-government employers and postings written in Arabic; "both" if you are not sure.)

## Step 4: save the answers
- Write `my/profile/settings.json` (this also creates the private `my/` folder):
  ```json
  {"language": "ar", "residence": {"country": "JO", "status": "citizen"}, "citizenships": ["JO"],
   "targets": {"countries": ["SA", "AE"], "remote": true, "roles": ["..."], "level": "mid"},
   "needs_sponsorship": {"SA": true, "AE": true}, "cv_languages": ["en", "ar"], "created": "YYYY-MM-DD"}
  ```
  `cv_languages` is `["ar"]`, `["en"]` or `["en", "ar"]` from question 7. The CV colour theme (`cv_theme`) is chosen later in `/cv`.
  Use ISO two-letter country codes. `needs_sponsorship` is true unless the user is a citizen or already holds a residence and work permit for that country.
- If the user is not sure about sponsorship, set `needs_sponsorship` to true for that country, add `"sponsorship_unsure": true`, and tell them why in one line.
- For each target country, read section 2 of `knowledge/countries/<code>.md` and tell the user in one line per country whether many jobs there are reserved for nationals (quote the guide, with its link). For remote, read sections 1 and 2 of `knowledge/countries/remote.md` instead (its sections differ) and tell them in one line how remote hiring usually works (employer of record or contractor).

## Step 5: next step
- Has a CV or LinkedIn PDF: tell them to run `/profile` and attach or give the file path. For LinkedIn: open your own profile, click "More" (or "Resources"), then "Save to PDF".
- Has nothing: run `/profile` and choose the interview; it takes about 20 minutes.
Then show the journey: `/profile`, `/cv`, `/linkedin` (optional), `/search`, `/score`, `/tailor`, `/track`, `/interview`, `/offer`, `/contract`, `/onboard`.
