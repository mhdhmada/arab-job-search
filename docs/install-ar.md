# دليل التثبيت على ويندوز

تحتاج أربعة أشياء: بايثون، ومكتبة pypdf، ومتصفح Edge أو Chrome، وClaude Code. التثبيت مرة واحدة، ويأخذ عادة من 15 إلى 30 دقيقة.

## الطريقة الأسهل: Claude يثبته لك
تحتاج Claude Code فقط (القسم 5). بعدها:
1. افتح Claude Code والصق هذه الرسالة:
   ```text
   ثبت لي هذا المشروع: https://github.com/mhdhmada/arab-job-search
   ```
2. يسألك أين ينشئ مجلد المشروع، مثل `C:\jobs\arab-job-search`. كل شغلك (ملفك، سيرك، الوظائف، العروض) يبقى داخل هذا المجلد.
3. ينزل المشروع، ويثبت بايثون ومكتبة pypdf إذا لم تكن موجودة، ثم يفحص جهازك. يستأذنك قبل تثبيت أي برنامج.
4. افتح المجلد في Claude Code واكتب `/start` (القسم 8).

إذا فضلت أن تثبت كل شيء بنفسك، اتبع الأقسام من 1 إلى 8.

## قبل أن تبدأ
- ويندوز 10 (الإصدار 1809 أو أحدث) أو ويندوز 11، وذاكرة 4 جيجابايت أو أكثر.
- **Claude Code يحتاج اشتراكا مدفوعا في Claude** (Pro أو Max أو Team أو Enterprise) أو حساب Console. الخطة المجانية في claude.ai لا تشمل Claude Code.

## 1. بايثون
1. ادخل إلى [python.org/downloads](https://www.python.org/downloads/) ونزّل **Python install manager**، أو ثبته من متجر مايكروسوفت (Microsoft Store) بالبحث عن Python install manager. الموقع الرسمي يقول إن النسختين متطابقتان ([المصدر](https://docs.python.org/3/using/windows.html)).
2. شغّل الملف واضغط Install. إذا سألك عن إضافة مجلد إلى PATH فهذا اختياري.
3. افتح PowerShell (من قائمة ابدأ اكتب PowerShell) واكتب:
   ```powershell
   python --version
   ```
   إذا ظهر رقم الإصدار (3.10 أو أحدث) فأنت جاهز. إذا لم يعمل الأمر جرّب `py --version`، واستخدم `py` بدل `python` في كل الأوامر.

## 2. مكتبة pypdf
في PowerShell:
```powershell
python -m pip install pypdf
```
هذه المكتبة الوحيدة التي يحتاجها النظام، وتستخدم لقراءة ملفات PDF والتأكد من أن أنظمة التوظيف (ATS) تستطيع قراءة سيرتك.

## 3. المتصفح
متصفح Microsoft Edge موجود أصلا في ويندوز 10 و 11، ولا تحتاج تثبيت شيء. يستخدمه النظام بدون نافذة لتحويل السيرة الذاتية إلى PDF، ولا يفتح أي موقع. إذا لم يكن Edge موجودا، ثبت Google Chrome.

السيرتان (ATS والمصممة) تستخدمان خطوطا موجودة أصلا في ويندوز (Segoe UI وCalibri)، فلا تحتاج تنزيل أي خط.

## 4. Git (موصى به)
ثبت [Git for Windows](https://git-scm.com/downloads/win). Claude Code يعمل بدونه (يستخدم PowerShell)، لكنه أفضل معه، وتحتاجه إذا أردت تنزيل التحديثات بسهولة.

## 5. Claude Code
اختر طريقة واحدة:
- **تطبيق سطح المكتب:** نزّل تطبيق Claude لويندوز من [هنا](https://claude.ai/claude-code/desktop-download?platform=win)، وافتح تبويب Code.
- **سطر الأوامر في PowerShell:**
  ```powershell
  irm https://claude.ai/install.ps1 | iex
  ```
  أو عبر winget:
  ```powershell
  winget install Anthropic.ClaudeCode
  ```
بعدها سجّل الدخول بحساب Claude الخاص بك عند أول تشغيل. التفاصيل الرسمية في [صفحة الإعداد](https://code.claude.com/docs/en/setup).

## 6. نزّل هذا المشروع
- **بدون Git:** في [صفحة المشروع على GitHub](https://github.com/mhdhmada/arab-job-search) اضغط الزر الأخضر Code ثم Download ZIP، وفك الضغط في مجلد مثل `C:\jobs\arab-job-search`.
- **مع Git:** في PowerShell:
  ```powershell
  git clone https://github.com/mhdhmada/arab-job-search C:\jobs\arab-job-search
  ```

## 7. افحص جهازك
افتح PowerShell داخل مجلد المشروع:
```powershell
cd C:\jobs\arab-job-search
```
```powershell
python tools/doctor.py
```
يجب أن ترى OK في كل سطر. أي سطر FAIL يكتب لك السبب والحل.

## 8. ابدأ
- **سطر الأوامر:** داخل مجلد المشروع اكتب `claude`، ثم اكتب `/start`.
- **تطبيق سطح المكتب:** افتح مجلد المشروع في تبويب Code، ثم اكتب `/start`.

سيسألك `/start` أسئلة قليلة، منها لغة سيرتك: العربية أو الإنجليزية أو كليهما. ثم يبني `/cv` لكل لغة اخترتها سيرتين: سيرة ATS للتقديم عبر المواقع، وسيرة مصممة ترسلها لشخص، بلون تختاره (emerald أو plum أو graphite).

اكتب `/` لترى كل الأوامر.

## مشاكل شائعة
| المشكلة | الحل |
|---|---|
| `python` غير معروف | جرّب `py`. أو أعد فتح PowerShell بعد التثبيت. |
| `pypdf missing` | `python -m pip install pypdf` |
| `No Edge or Chrome found` | ثبت Chrome، أو حدد مسار المتصفح في المتغير `AJS_BROWSER`. |
| الحروف العربية تظهر رموزا في PowerShell | الملفات سليمة، المشكلة في عرض الطرفية فقط. افتح ملف PDF نفسه. |
| تحذير من ويندوز عند تشغيل أمر التثبيت | ثبت فقط من الروابط الرسمية المكتوبة هنا. |

## الخصوصية
بياناتك (السيرة، الملف الشخصي، صورتك إن أضفتها، المتتبع، العروض، العقود) تحفظ فقط في مجلد `my/` على جهازك، وGit يتجاهله. إذا عملت نسخة (Fork) من هذا المشروع على GitHub فهي **عامة**: لا ترفع مجلد `my/` أبدا، وشغّل `python tools/scan_repo.py` قبل أي رفع.
