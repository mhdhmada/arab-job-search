---
description: تابع طلباتك واكتب رسائل المتابعة (Track applications and draft follow-ups)
argument-hint: "[update text, e.g. 'applied to 003 today' or 'interview with 005 on 2026-12-20']"
---

# /track: tracker and follow-ups

The tracker is `my/tracker.csv` (opens in Excel). Statuses: lead, checked, ready, applied, interview, offer, signed, rejected, withdrawn, no_response, closed, skipped.

## If the user reports news ($ARGUMENTS or their message)
Translate it into tracker updates and run them, for example:
- applied today: `python tools/tracker.py update <id> --status applied --date <today>`
- interview set: `python tools/tracker.py update <id> --status interview --next "Interview (phone/video/onsite) with <name>" --next-date <date>` then suggest `/interview <id>`
- offer: `python tools/tracker.py update <id> --status offer` then suggest `/offer <id>`
- rejected: `python tools/tracker.py update <id> --status rejected --notes "<what they said>"`, then one encouraging line and one concrete lesson if the user wants it
- they sent a follow-up: `python tools/tracker.py update <id> --followup --date <date>`
If the id is unclear, run `python tools/tracker.py list --open` and ask.

## Otherwise: the weekly review
1. Run `python tools/tracker.py list --open` and `python tools/tracker.py due`.
2. Summarize in Arabic: counts by status, what is due, and the single most useful next action.
3. For each due follow-up, draft a short message in the application's language (60 to 120 words): thank them, restate interest in the exact role, one concrete reminder of fit from the CV, one polite question about the timeline. No pressure, no "just checking in". Save drafts in `my/jobs/<id>/followup-<n>.md`. Address it to the tracker's `contact`; if it is empty, ask the user who to send it to (the recruiter's name and e-mail from their messages, or the employer's careers e-mail), and record it with `--contact`. The user sends it themselves, then tells you so you can record it.
4. Rules: first follow-up 7 days after applying, a second one 7 days later at most, then stop; after 30 days with no reply, suggest `--status no_response` and moving on. After an interview, a thank-you note within 24 hours.
5. If many applications got no reply, look for a pattern (score below 60, stale postings, missing keywords, wrong country rules) and suggest one change.
