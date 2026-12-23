---
description: الخطوات الأولى بعد توقيع العقد: التأشيرة والوثائق وأول 90 يوما (First steps after signing)
argument-hint: "<tracker id>"
---

# /onboard: after signing

Read the tracker row (country, notes), `my/contracts/<id>/review.md` and the signed contract in `my/contracts/<id>/` for the start date and probation length. If they are not there, ask the user. Then read sections 3, 4, 5, 6 and 7 of `knowledge/countries/<code>.md` and `knowledge/guides/onboarding.md`.

## Step 1: personal checklist (save to `my/onboarding-<id>.md`)
Build a dated checklist from the start date backwards. Use only steps in the country guide (section 6 and 3), each with its official link. Typical groups, if the guide covers them:
1. Documents: passport validity, degree certificates and their attestation, police certificate if asked, photos. Explain what attestation means in that country from the guide; if the guide marks it as not verified, say so and give the official link.
2. Visa and permit: who applies (usually the employer), what the user must send, medical test, entry visa, then the residence card or ID.
3. Arrival: residence ID, bank account, phone line, social insurance or pension registration, health insurance card.
4. Money: first salary timing, wage protection system if the guide mentions it, tax and social insurance from section 5.
5. Housing and family: only general points the guide supports; otherwise say "اسأل صاحب العمل".
Where section 7 says a step is not verified, list it under "تحقق من هذا مع صاحب العمل أو الجهة الرسمية" with the official link.

## Step 2: protect yourself
- Keep copies of the signed contract, offer and all e-mails in `my/contracts/<id>/`.
- Do not hand over your passport to be kept by anyone unless the law in the guide allows it; if the guide does not cover it, tell the user to check the official source.
- Never pay recruitment or visa fees that the employer should pay; if asked, check the guide and the official portal first.
- If the country has an official contract record, wage protection system or labour complaint channel in the guide, give the link. If the guide has none, say we did not verify one and suggest the labour ministry's official website.

## Step 3: first 90 days plan
Write a short plan in Arabic: weeks 1 to 2 (people, tools, expectations), weeks 3 to 6 (first small win), weeks 7 to 12 (one measurable result), plus a probation reminder with its length from the contract. Use `knowledge/guides/onboarding.md`.

## Step 4: close the search
- Suggest withdrawing other open applications politely (offer to draft a short note) and updating LinkedIn themselves (`/linkedin` can draft the text).
- `python tools/tracker.py list --open`, then mark the others `withdrawn` when the user confirms.
- Congratulate them in one line.
