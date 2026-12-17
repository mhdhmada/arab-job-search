---
description: ابحث عن وظائف حسب بلدك والبلدان التي تريدها (Search for jobs by country)
argument-hint: "[country codes or role, optional, e.g. SA AE data analyst]"
---

# /search: find real, open jobs

Read `my/profile/settings.json` and the profile (`my/profile/profile.en.json`, or `profile.ar.json` if the user chose Arabic only) for targets, roles, level and citizenships. If they disagree on target countries or roles, `settings.json` wins (it is the user's latest choice): tell the user and offer to update `custom.targets` in the profile. $ARGUMENTS may narrow the countries or roles.

Important facts to tell the user once:
- Search engines often return postings that are already closed. So every lead is checked on the employer's own page before it counts.
- LinkedIn, Bayt, GulfTalent and Indeed block or forbid automated reading. You will give links that the user opens, and the user pastes postings back into `/score`.

## Step 1: plan per country
For each target country, read section 1 (boards) and section 2 (nationals-only rules) of `knowledge/countries/<code>.md`. For remote work read `knowledge/countries/remote.md`: its sections differ (1 boards, 2 employer-of-record and contractor work, 3 getting paid, 4 sanctions, 5 residence).

## Step 2: links the user opens (no fetching)
Give a short list per country, built from section 1 of the guide:
- LinkedIn search link: `https://www.linkedin.com/jobs/search/?keywords=<role>&location=<city or country>&f_TPR=r604800` (URL-encode; `f_TPR=r604800` limits to the past week). For remote jobs add `&f_WT=2` and use the region the employer hires from as the location (for example "Middle East" or "Worldwide"). Recommend saving it as a job alert in LinkedIn. Never open these links yourself.
- The country boards and the government platforms from the guide, each with its note (for example "يحجب القراءة الآلية: افتحه بنفسك").
- Suggest setting alerts on 2 or 3 of them rather than visiting 10 sites.

## Step 3: employer postings you may read
Find postings on employers' own careers pages and public applicant systems (Greenhouse, Lever, Workable, Ashby, SmartRecruiters and similar).
- With WebSearch (at most 10 queries per run): the role, city or country, and applicant-system sites, for example
  `"Data Analyst" Riyadh (site:boards.greenhouse.io OR site:job-boards.greenhouse.io OR site:jobs.lever.co OR site:apply.workable.com OR site:jobs.ashbyhq.com OR site:jobs.smartrecruiters.com)`
  plus Arabic queries such as `وظيفة "محلل بيانات" الرياض`. Never put the user's name or contact details in a query.
- Without WebSearch (not available, or the user prefers not): ask the user for 5 to 10 employers they would like to work for, or suggest well-known employers in their field and country and say they are suggestions. Then read each employer's careers page, or its public applicant-system listing, for example `https://boards-api.greenhouse.io/v1/boards/<company>/jobs`, `https://api.lever.co/v0/postings/<company>?mode=json` or `https://api.smartrecruiters.com/v1/companies/<company>/postings?q=<role>`. A wrong company slug simply returns nothing: say so and move on.

For each promising posting:
1. Add it to the tracker to get an id: `python tools/tracker.py add --company "<company>" --role "<title>" --country <CC> --city "<city>" --url "<url>" --source "<site>" --status lead`. For a remote job use `--country REMOTE --remote` and put the employer's country in `--notes`. To correct a row later: `python tools/tracker.py update <id> --company ... --role ... --url ...`.
2. Save the page itself, not a summary: `python tools/fetch_page.py "<posting url>" --out my/jobs/<id>`. WebFetch returns a summary, which hides the text that `job_check.py` must inspect, so use WebFetch only to browse listings, never as the saved copy. If fetch_page says REFUSED (blocked site, robots.txt, CAPTCHA or login), do not try another way: give the user the link to open and ask them to paste the text into `/score`.
3. Run the command fetch_page prints: `python tools/job_check.py --in my/jobs/<id>/posting-raw.html --country <CC or REMOTE> --profile my/profile/profile.<lang>.json --save my/jobs/<id>` (the file may end in `.txt`). If the page shows a date that job_check missed, add `--posted YYYY-MM-DD`.
4. Keep GO and CHECK results. For CLOSED, nationals-only (when the user is not a national) or scam signals, update the row (`python tools/tracker.py update <id> --status closed` or `--status skipped --notes "<reason>"`) and say why in one line. If the page cannot be fetched, keep the row as a lead and mark it "unverified".

## Step 4: record and report
- Show a table in Arabic: role, company, city, freshness (from job_check), verified or not, one line on fit.
- Ask the user which ones to score in detail with `/score`, and remind them to paste any posting they find on LinkedIn, Bayt or GulfTalent into `/score`.
