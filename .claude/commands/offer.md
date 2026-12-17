---
description: قيّم عرض العمل وابحث عن الرواتب وتفاوض (Evaluate an offer, research salaries, negotiate)
argument-hint: "<tracker id> [paste the offer or give the file path]"
---

# /offer: evaluate the offer and prepare the negotiation

Not financial advice. Read `knowledge/guides/negotiation.md` and `knowledge/countries/<code>.md` (sections 4 and 5) for the job's country.

## Step 1: get the offer
- Pasted text: save to `my/offers/<id>/offer.txt`. PDF or Word file: `python tools/import_cv.py "<file>" --out my/offers/<id>/offer.txt`.
- Extract every money item into a table, monthly and yearly, and save it to `my/offers/<id>/evaluation.md` with the rest of this review: basic salary, housing, transport, other allowances, bonus (guaranteed or not), commission, end-of-service or gratuity, annual flight tickets, medical insurance (for family too?), schooling, relocation, sign-on, leave days, working hours, probation, notice, start date, contract type. Mark anything not stated as "not in the offer: ask".

## Step 2: what it is really worth
- End-of-service or severance: use the rule and article number from section 4 of the country guide, labelled "estimate". Check which wage it uses in the row "أجر حساب نهاية الخدمة": in some countries it is the basic wage only (the UAE guide says so), so a small basic means a small gratuity. If that row says "لم نتحقق" or is missing, calculate it both ways (basic only, and basic plus fixed allowances) and write "لم نتحقق".
- Tax and social insurance for the user's case from section 5 of the guide (with links). If the guide says unverified, say so.
- Convert to the user's home currency for comparison: use the peg or central-bank rates in section 5 of the job country's guide and of the home country's guide (a cross rate through the US dollar is fine), each with its date, or ask the user for today's rate from their bank. Always show the rate, its date and "not today's rate: check with your bank".

## Step 3: market check
- Start with the salary sources listed in section 5 of the guide. Then WebSearch for the role, level and city in recent salary guides (Hays, Michael Page, Cooper Fitch, Robert Walters, Glassdoor and similar), and national statistics. Search with the role and city only, never the user's details.
- If WebSearch is not available or the salary guides are behind download forms, say the market check could not be completed, give the links for the user to open, and do not estimate a number.
- Show a range per source with its link, year, currency, monthly or yearly, and gross or net. Give a confidence level (high, medium, low) based on how many sources agree. If the data is thin, say so; never make a number up.
- If the user has several offers, compare them side by side, including the non-money items they care about (growth, stability, location, visa, family).

## Step 4: negotiation
- Decide with the user what to ask for (one or two items: basic salary, housing, start date, title, remote days, flights for family). Base the ask on the market range and the user's real strengths.
- Draft a polite e-mail or call script in the offer's language (Arabic and English templates in the guide). Save to `my/offers/<id>/negotiation.md`. The user sends it.
- Warn about common risks: a verbal promise not in writing, a "basic" that is a small part of the total, a probation longer than the legal maximum in section 4.

## Step 5: record
`python tools/tracker.py update <id> --status offer --notes "<short summary>"`. When the user accepts, suggest `/contract <id>` before signing.
