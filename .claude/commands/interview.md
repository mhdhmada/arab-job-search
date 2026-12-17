---
description: حضّر للمقابلة وتدرب بمقابلة تجريبية (Interview preparation and mock interview)
argument-hint: "<tracker id> [mock]"
---

# /interview: preparation and mock interview

Input: a tracker id ($ARGUMENTS). Add "mock" to go straight to the mock interview. Read `knowledge/guides/interview.md`, `my/jobs/<id>/posting.txt`, `my/jobs/<id>/score.md`, the tailored CV `my/jobs/<id>/cv.<lang>.json` (or `my/profile/profile.<lang>.json` if there is none; `<lang>` is a language from `cv_languages` in `my/profile/settings.json`) and `my/profile/stories.md`.
- No `posting.txt` but a saved or pasted posting: run `python tools/job_check.py` on it first, as in `/score`, and read only the cleaned text.
- No `score.md`: compare the posting with the profile yourself and say the job was not scored.
- No `stories.md`: build 3 to 5 stories with the user now, in the guide's format, with `[أضف: ...]` for missing parts, and save them to `my/profile/stories.md`.

## Part 1: preparation pack (save to `my/interviews/<id>-prep.md`)
1. Ask: interview date, format (phone, video, onsite, panel, assessment), language (Arabic or English), and the interviewer's name and role if known.
2. Company brief: what they do, recent news, products, size. Use WebSearch and WebFetch on the company's own site and reputable news; give each fact with its link. If WebSearch is not available or little is published, use the posting and the company's own site, and mark what you could not find as "لم نتحقق". Never search with the user's personal details.
3. 12 likely questions: 4 about the role's skills (from the posting), 4 behavioral (matched to stories), and 4 common in the region: "tell me about yourself", "why this country or company", notice period and visa status, expected salary (use the salary sources in section 5 of the country guide, as in `/offer` Step 3; give a range, not one number, and only if the user wants to answer).
4. For each question: which story or fact to use (from `stories.md`), and 3 bullet points for the answer. Never invent a story. If a question has no matching story, ask the user for a real example.
5. 5 smart questions for the user to ask them (team, first 90 days, how success is measured, next steps, visa and onboarding timeline).
6. Logistics: what to bring (CV copies, ID, certificates), time zone for video calls, test the link and camera.

## Part 2: mock interview (when the user says go)
- Ask one question at a time in the interview's language. Wait for the answer.
- Give three scores from 1 to 5: relevance, evidence (specific example and number) and structure (STAR), their total out of 15, and one sentence of feedback.
- Then show an improved version that uses only facts the user gave. Where a fact is missing, write `[أضف: ...]` (`[add: ...]` in an English interview) and ask for it; never fill it in yourself.
- After 6 to 8 questions, or earlier if the user says stop, give a summary: strongest answer, weakest answer, the one habit to fix, and save it to `my/interviews/<id>-mock.md`.
- Afterwards, remind the user to update `/track` and to send a thank-you note within 24 hours (offer to draft it).
