# arab-job-search

نظام عربي للبحث عن عمل يعمل داخل Claude Code. يأخذك خطوة بخطوة من "ما عندي سيرة ذاتية" إلى عقد موقع، أينما كنت تعيش وأينما أردت أن تعمل.

[English summary below](#english)

## ماذا يفعل
- يبني ملفك المهني من مقابلة قصيرة، أو من سيرتك الحالية، أو من ملف PDF تنزله من لينكدإن.
- يصنع سيرتك الذاتية PDF بالعربية أو الإنجليزية أو كليهما، حسب اختيارك، وبشكلين: سيرة بسيطة متوافقة مع أنظمة التوظيف (ATS) للتقديم عبر المواقع، وسيرة مصممة بثلاثة ألوان ترسلها لشخص. ثم يقرأ النص من كل ملف ليتأكد أن أنظمة التوظيف تستطيع قراءته.
- يكتب نصوص حسابك في لينكدإن (العنوان، النبذة، الخبرة، المهارات) ومسودات منشورات من خبرتك الحقيقية، وأنت تنسخها وتلصقها بنفسك.
- يبحث عن وظائف حسب بلد إقامتك والبلد الذي تريده: دول الخليج الست، مصر، الأردن، لبنان، العراق، فلسطين، سوريا، دول المغرب العربي، والعمل عن بعد.
- يفحص كل إعلان قبل أن تتعب عليه: هل هو للمواطنين فقط، هل يحتاج كفالة، هل هو قديم أو مغلق، هل فيه علامات احتيال، هل فيه نص مخفي موجه للذكاء الاصطناعي.
- يعطي كل وظيفة درجة توافق من 100، ثم يجهز سيرة ورسالة تغطية خاصة بها.
- يتابع طلباتك ويكتب مسودات رسائل المتابعة في وقتها.
- يحضرك للمقابلة، ويعمل معك مقابلة تجريبية ويقيّم إجاباتك.
- يقيّم العرض ويقارن الراتب بالسوق مع المصادر، ويكتب لك مسودة تفاوض.
- يراجع العقد مقابل أساسيات قانون العمل في البلد، مع روابط النصوص الرسمية.
- يرتب خطواتك بعد التوقيع: التأشيرة، الإقامة، وأول 90 يوما.

## ما لا يفعله أبدا
- لا يقدّم على أي وظيفة، ولا يرسل أي رسالة باسمك. هو يجهّز، وأنت ترسل.
- لا يدخل إلى لينكدإن، ولا يسحب منه شيئا، ولا ينشر فيه. يكتب لك النص في ملف على جهازك، ويعطيك رابط بحث تفتحه بنفسك.
- لا يتجاوز CAPTCHA أو Cloudflare. مواقع مثل Bayt وGulfTalent تفتحها أنت وتلصق نص الإعلان.
- لا يخترع أي معلومة، لا في سيرتك ولا عن أي بلد.
- ليس استشارة قانونية أو مالية.

## ماذا تحتاج
- ويندوز 10 أو 11. (الأدوات تبحث عن المتصفح على ماك ولينكس أيضا، لكن الاختبار تم على ويندوز.)
- **اشتراك مدفوع في Claude يشمل Claude Code** (Pro أو Max أو Team أو Enterprise) أو حساب Console. الخطة المجانية في claude.ai لا تشمل Claude Code.
- بايثون 3.10 أو أحدث، ومكتبة pypdf، ومتصفح Edge (موجود في ويندوز) أو Chrome. يثبتها Claude لك إذا طلبت منه.
- الاختبارات تعمل تلقائيا على ويندوز (بايثون 3.10 و 3.12) مع كل تعديل على المشروع.

## التثبيت: اطلب من Claude
1. افتح Claude Code: تطبيق Claude على الكمبيوتر (تبويب Code)، أو `claude` في الطرفية. طريقة تثبيته في [القسم 5 من الدليل](docs/install-ar.md#5-claude-code).
2. الصق هذه الرسالة:
   ```text
   ثبت لي هذا المشروع: https://github.com/mhdhmada/arab-job-search
   ```
3. يسألك Claude أين ينشئ مجلد المشروع، ثم ينزله ويثبت ما يحتاجه ويفحص جهازك. يستأذنك قبل تثبيت أي برنامج.
4. افتح المجلد في Claude Code واكتب `/start`. كل شغلك بعدها يبقى داخل هذا المجلد.

> For Claude Code: the install steps are in [INSTALL.md](INSTALL.md). Ask the user for the project folder first, before downloading or installing anything.

## التثبيت اليدوي
إذا فضلت أن تثبت بنفسك، اتبع [دليل التثبيت خطوة بخطوة](docs/install-ar.md). باختصار، داخل مجلد المشروع:
```powershell
python -m pip install pypdf
```
```powershell
python tools/doctor.py
```
```powershell
claude
```
ثم اكتب `/start`.

## الرحلة في 12 أمرا
| الأمر | ماذا يفعل | أين يحفظ |
|---|---|---|
| `/start` | يفحص جهازك ويسألك عن وضعك وأهدافك | `my/profile/settings.json` |
| `/profile` | يبني ملفك من سيرتك أو من مقابلة | `my/profile/` |
| `/cv` | سيرتك PDF بالعربية أو الإنجليزية أو كليهما، بشكلين: ATS ومصممة | `my/cv/` |
| `/linkedin` | نصوص حسابك في لينكدإن ومسودات منشورات، تنسخها بنفسك | `my/linkedin/` |
| `/search` | يبحث عن وظائف في البلدان التي اخترتها | `my/jobs/` و `my/tracker.csv` |
| `/score` | يفحص الإعلان ويقيّم التوافق | `my/jobs/<id>/score.md` |
| `/tailor` | سيرة ورسالة تغطية لوظيفة محددة | `my/jobs/<id>/` |
| `/track` | حالة الطلبات ومسودات المتابعة | `my/tracker.csv` |
| `/interview` | تحضير ومقابلة تجريبية | `my/interviews/` |
| `/offer` | تقييم العرض ومسودة التفاوض | `my/offers/` |
| `/contract` | مراجعة العقد بندا بندا | `my/contracts/` |
| `/onboard` | الخطوات بعد التوقيع | `my/onboarding-<id>.md` |

إذا ضعت، اكتب `/start` أو اسأل "ما الخطوة التالية؟".

## خصوصيتك
- ملفاتك الشخصية (الملف المهني، السير، المتتبع، العروض، العقود) تحفظ في مجلد `my/` على جهازك فقط، وملف `.gitignore` يمنع رفعه إلى Git.
- **انتبه: أي Fork لهذا المشروع على GitHub عام ويراه الجميع.** لا ترفع مجلد `my/` ولا ملفات سيرتك. قبل أي رفع شغّل:
  ```powershell
  python tools/scan_repo.py
  ```
- عند استخدام Claude Code، ما تكتبه والملفات التي يقرؤها Claude ترسل إلى Claude لمعالجتها، مثل أي محادثة مع Claude. "على جهازك فقط" تعني أن الملفات لا ترفع إلى GitHub ولا إلى أي موقع آخر.
- البحث على الويب يستخدم المسمى الوظيفي والمهارات فقط، لا اسمك ولا رقمك ولا بريدك.

## الدول المغطاة
السعودية، الإمارات، الكويت، قطر، البحرين، عُمان، مصر، الأردن، لبنان، العراق، فلسطين، سوريا، المغرب، الجزائر، تونس، ليبيا، موريتانيا، والعمل عن بعد.

لكل بلد دليل فيه: مواقع التوظيف، الوظائف المحصورة بالمواطنين، التأشيرة، أساسيات قانون العمل مع أرقام المواد، الرواتب والضرائب، الخطوات بعد التوقيع، وما لم نتحقق منه بعد. كل معلومة معها رابط مصدرها. آخر مراجعة: 2026-12-16. [فهرس الأدلة](knowledge/countries/README.md)

القوانين تتغير. قبل أي قرار ارجع إلى الرابط الرسمي، واسأل محاميا مرخصا أو وزارة العمل في البلد.

## جرّب قبل أن تبدأ
في `examples/sample-persona/` شخصية وهمية بالكامل (رنا حداد، محللة بيانات من عمّان) مع ملفها، ووظيفة تجريبية، ورسالتي تغطية، وعرض عمل وعقد وهميين لتجربة `/offer` و`/contract`.

شكل النتيجة قبل أن تثبت أي شيء:
- سيرة ATS: [بالإنجليزية](examples/sample-persona/output/cv-en.pdf)، [بالعربية](examples/sample-persona/output/cv-ar.pdf).
- السيرة المصممة (لون emerald): [بالإنجليزية](examples/sample-persona/output/cv-designed-en.pdf)، [بالعربية](examples/sample-persona/output/cv-designed-ar.pdf).
- نصوص لينكدإن: [الحساب بالإنجليزية](examples/sample-persona/linkedin/profile.en.md)، [الحساب بالعربية](examples/sample-persona/linkedin/profile.ar.md)، [منشوران](examples/sample-persona/linkedin/posts.ar.md).
- رسالة التغطية: [بالإنجليزية](examples/sample-persona/output/letter-en.pdf)، [بالعربية](examples/sample-persona/output/letter-ar.pdf).

### أي سيرة ترسل؟
- **سيرة ATS** (عمود واحد): للتقديم عبر مواقع التوظيف ونماذج الشركات، لأن برنامجا يقرؤها قبل أي إنسان.
- **السيرة المصممة** (عمود جانبي، أرقامك الأقوى في بطاقات، مهارات في مربعات): لشخص، في بريد إلى مسؤول التوظيف، أو رسالة لينكدإن، أو توصية، أو مطبوعة في المقابلة. تمر بنفس فحص قراءة النص. ألوانها ثلاثة: emerald (أخضر) وplum (بنفسجي) وgraphite (رمادي)، وتختار اللون مرة واحدة في `/cv`.
- **اللغة:** تختار في `/start` العربية أو الإنجليزية أو كليهما، فيبني النظام اللغات التي اخترتها فقط. الإنجليزية لأغلب الشركات الخاصة والدولية، والعربية للجهات الحكومية وشبه الحكومية والإعلانات المكتوبة بالعربية.
- **الصورة** اختيارية، وتظهر في السيرة المصممة فقط، وتبقى في مجلد `my/` على جهازك. بدون صورة تظهر الأحرف الأولى من اسمك.

يمكنك تجربة الأدوات عليها:
```powershell
python tools/build_cv.py examples/sample-persona/profile.ar.json --out my/cv/sample-ar.pdf
python tools/build_cv.py examples/sample-persona/profile.ar.json --out my/cv/sample-designed-ar.pdf --style designed --theme plum
```
ولتشغيل كل الاختبارات:
```powershell
python tests/run_tests.py
```

## الأمان والمصادر
- [SECURITY.md](SECURITY.md): ماذا تفعل كل أداة، ما الذي يتصل بالإنترنت، كيف راجعنا الكود الخارجي، وكيف جمعنا معلومات الدول.
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md): الكود والأفكار المأخوذة من مشاريع أخرى وتراخيصها.

## المساهمة
وجدت معلومة قديمة عن بلد؟ افتح Issue واكتب البلد والقسم والرابط الرسمي الجديد. لا تكتب أي بيانات شخصية في الـ Issue.

## الترخيص والشكر
- الترخيص: MIT. راجع [LICENSE](LICENSE).
- مبني على [ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) (MIT).
- أفكار من [career-ops](https://github.com/santifer/career-ops) و[JSON Resume](https://github.com/jsonresume/resume-schema) و[awesome-resume-templates](https://github.com/awesome-resume-templates/html-resume-templates) (كلها MIT).
- إعداد: Mohammed Hmada (@mhdtube)

---

## English

**arab-job-search** is an Arabic-first job-search system that runs inside Claude Code. It takes a job seeker from no CV to a signed contract: profile from an interview or an existing CV, CVs in Arabic, English or both, each in two styles (a one-column ATS CV for online portals, and a designed CV in three colour themes for sending to a person; every PDF is checked by extracting its text), LinkedIn profile text and post drafts that you copy and paste yourself, job search for the six GCC countries, Egypt, the Levant, Iraq, the Maghreb and remote work, posting checks (nationals-only, visa sponsorship, stale or closed postings, scam signals, hidden prompt injection), fit scoring, tailored CVs and cover letters, an application tracker with follow-up drafts, interview prep with mock interviews, offer evaluation and negotiation drafts, contract review against each country's labour-law basics, and post-signing steps.

- It never applies or sends anything for you, never opens, reads or posts on LinkedIn (it only drafts text in a local file), and never bypasses a CAPTCHA, Cloudflare or a login.
- Country guides cite a source for every fact (as of 2026-12-16). They are not legal advice.
- Personal data stays in `my/`, which git ignores. A GitHub fork is public: run `python tools/scan_repo.py` before any push.
- Requires a paid Claude plan that includes Claude Code (Pro, Max, Team or Enterprise) or a Console account, Python 3.10+, `pypdf`, and Microsoft Edge or Google Chrome. Tested on Windows.
- Easiest install: open Claude Code and paste `Install this project: https://github.com/mhdhmada/arab-job-search`. Claude follows [INSTALL.md](INSTALL.md): it asks where to create the project folder, downloads the project, installs Python and `pypdf` if needed (asking before installing any program), runs `tools/doctor.py`, and hands over to `/start`.
- Manual quick start: `python -m pip install pypdf`, `python tools/doctor.py`, then open the folder in Claude Code and type `/start`.

MIT license. Built on [ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) (MIT). See `SECURITY.md` and `THIRD_PARTY_NOTICES.md`.
