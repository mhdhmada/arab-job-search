---
description: راجع عقد العمل مقارنة بأساسيات قانون العمل في البلد (Review a contract against the country's labour-law basics)
argument-hint: "<tracker id> [file path]"
---

# /contract: contract review (not legal advice)

Start and end your answer, and `my/contracts/<id>/review.md`, with this notice, in Arabic: "هذه مراجعة معلوماتية تقارن نص العقد بالقواعد الأساسية المنشورة، وليست استشارة قانونية. القرار النهائي لك، ويمكنك سؤال محام مرخص أو وزارة العمل في البلد."

## Step 1: get the contract and the country
- File: `python tools/import_cv.py "<file>" --out my/contracts/<id>/contract.txt` (it reads PDF and DOCX). Pasted text: save to the same path. Scanned images cannot be read: ask the user to type the key clauses.
- Ask which country's law applies (usually where the job is; free zones such as DIFC or ADGM in the UAE may have their own rules: say so if relevant).
- Read sections 3, 4 and 7 of `knowledge/countries/<code>.md` and `knowledge/guides/contract-review.md`.

## Step 2: clause by clause
Make a table (save to `my/contracts/<id>/review.md`): clause | what the contract says (short quote) | the basic rule from the guide | article and link | status.
Status is one of: "يتوافق مع القاعدة الأساسية" (matches), "اسأل عنه" (unclear or missing, ask the employer), "تنبيه" (looks worse than the basic rule in the guide, or risky). A clause that matches the basic rule but is worse than the written offer (lower pay, fewer benefits, longer probation) is "تنبيه" with the note "أقل مما في العرض".
Cover at least the checklist in `knowledge/guides/contract-review.md`: parties and job title, start date, contract type and length, probation, salary breakdown and payment, allowances, working hours and overtime, annual leave and public holidays, sick leave, notice, end-of-service or severance, non-compete and confidentiality, side work and intellectual property, deductions, who pays visa and recruitment costs, flights and repatriation, governing language (Arabic version prevails in several countries), applicable law and disputes.

## Step 3: rules for this review
- Use only the rules and article numbers in the country guide. Section 4 has rows for overtime (العمل الإضافي), weekly rest, sick leave, public holidays, passport keeping (جواز السفر والوثائق), recruitment and visa fees, wage deductions and the wage used for end of service. If a row says "لم نتحقق", or the guide does not cover the topic at all, write "لم نتحقق في دليل البلد", use the general point from `contract-review.md` (for example: an employer keeping the passport, or charging the worker recruitment or visa costs, is a warning sign), link the official law text from section 4, and set the status to "اسأل عنه" or "تنبيه". Never fill a gap from memory.
- Never say a clause is "illegal" or "legal": say it "looks different from the basic rule in article X" and recommend asking the employer or a lawyer.
- Compare the contract with the offer (`my/offers/<id>/`) and list every difference in money, title, dates and benefits.
- Point to the official way to check the contract where the guide gives one (for example an online contract record on the ministry platform).

## Step 4: questions and next step
- Draft polite questions for the employer about every "اسأل عنه" and "تنبيه" item, in the contract's language. Save to `my/contracts/<id>/questions.md`. The user sends them.
- Never tell the user to sign or not to sign. When they sign, ask them to save the signed copy in `my/contracts/<id>/` (for example `signed.pdf`), run `python tools/tracker.py update <id> --status signed --notes "start <YYYY-MM-DD>"`, and suggest `/onboard <id>`.
