# Install arab-job-search with Claude Code

These are the steps for Claude Code when a user shares this repository's link and asks you to install it. Talk to the user in their language (Arabic unless they write in another), one short step at a time.

Repository: https://github.com/mhdhmada/arab-job-search

## 1. Agree on the folder (first, before anything else)
- Ask this before you download, install or run anything, then wait for the answer. If you already downloaded a copy only to read this page, do not install there: it is not the user's folder.
- Ask the user where to put the project. Suggest `C:\jobs\arab-job-search` on Windows, or `~/jobs/arab-job-search` on macOS and Linux.
- Tell them in one line why: all their work (profile, CVs, saved jobs, offers, contracts) stays inside this folder, in `my/`.
- Use the folder they choose. If it exists and is not empty, ask before using it. Never delete or overwrite anything that is already there.

## 2. Download the project into the folder
- If `git --version` works: `git clone https://github.com/mhdhmada/arab-job-search "<folder>"`
- Without git, on Windows (PowerShell):
  ```powershell
  $zip = "$env:TEMP\arab-job-search.zip"
  Invoke-WebRequest https://github.com/mhdhmada/arab-job-search/archive/refs/heads/main.zip -OutFile $zip -UseBasicParsing
  Expand-Archive $zip "$env:TEMP\arab-job-search-zip" -Force
  New-Item -ItemType Directory -Force "<folder>" | Out-Null
  Copy-Item "$env:TEMP\arab-job-search-zip\arab-job-search-main\*" "<folder>" -Recurse -Force
  ```
- Without git, on macOS or Linux: download the same ZIP with `curl -L -o`, unzip it, and copy the contents of `arab-job-search-main` into the folder.
- Check that `<folder>/.claude/commands/start.md` exists.

## 3. Python 3.10 or newer
- Try `python --version`, then `py --version` on Windows, or `python3 --version`. On Windows, a `python` that opens the Microsoft Store or prints nothing does not count.
- If none works, tell the user Python is needed and ask before installing it:
  - Windows: `winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements` (tell them this accepts the Python and winget terms). If winget is missing, send them to https://www.python.org/downloads/ and wait.
  - macOS: `brew install python` if Homebrew is installed, otherwise https://www.python.org/downloads/.
  - If `python` is still not found after installing on Windows, try `py`, or the full path `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`, or ask the user to restart Claude Code.
- Use the command that works (`python`, `py` or `python3`) in every later step.

## 4. The one Python library
Inside the folder: `<python> -m pip install --user -r requirements.txt`

## 5. Check the computer
Inside the folder: `<python> tools/doctor.py`
Every line should say OK. A FAIL line prints its fix: follow it, then run doctor again. PDFs are printed with Microsoft Edge, which comes with Windows; on macOS install Google Chrome if doctor asks for it.

## 6. Hand over
The project's commands only work when Claude Code runs inside the folder.
- If you can move this session into the folder, do it, and tell the user.
- Otherwise tell them how to open it:
  - Claude desktop app: open the Code tab and choose the folder.
  - Terminal: `cd "<folder>"` and then `claude`.
- If Claude Code asks whether to trust the folder, they answer yes. The project's own settings then let its tools run without a prompt each time, and still ask before anything is pushed or installed.
- Then they type `/start`.

## While installing
- Install only what this page lists. Ask the user before installing any program.
- Do not change system settings, and do not ask for administrator rights unless an installer asks the user itself.
- Do not ask for, read or store any personal data during installation. That starts with `/start`, inside `my/`.
- If a step fails, show the user the exact error and the fix in one or two lines, then retry or stop. Do not work around a failing check.
