# Third-party notices

## ai-job-search (MIT)
- Source: https://github.com/ai-job-search-dev/ai-job-search, commit `babd3443e7f6b109d621108dfda1016cc595c089` (2026-12-16).
- Copied unchanged: `tools/posting_guard.py` and `tools/page_decode.py` (with LF line endings, SHA-256 starts with `369b1b1b9b8d1e227e9d` and `34c124517ae468483722`; `tests/run_tests.py` checks the first).
- Adapted (rewritten, not copied): the job evaluation gates, weights and thresholds in `knowledge/guides/scoring.md`; the idea of a posting gate, a tracker with status vocabulary and follow-up drafting; the `.claude/settings.json` deny list for secrets and outbound uploads.

```
MIT License

Copyright (c) 2026 Mads Lorentzen and ai-job-search contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Ideas only (no code or text copied)
- JSON Resume schema (MIT, (c) 2024 JSON Resume), https://github.com/jsonresume/resume-schema: the profile files use its field names.
- career-ops (MIT, (c) 2026 Santiago Fernandez de Valderrama), https://github.com/santifer/career-ops: STAR stories with a reflection line and a source line, follow-up cadence, a fact check before rendering.
- awesome-resume-templates, template `20-rtl-multilingual` (MIT, (c) 2026 Awesome HTML Resume Templates contributors), https://github.com/awesome-resume-templates/html-resume-templates: one HTML layout for both directions with CSS logical properties and system fonts.

## Runtime dependencies (installed by the user, not included here)
- pypdf (BSD-3-Clause), https://github.com/py-pdf/pypdf
- Microsoft Edge or Google Chrome (used headless to print HTML to PDF)
