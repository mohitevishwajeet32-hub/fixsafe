# Changelog

## 2.3.0 (28 December 2026)

- Added a GitHub Action that checks each pull request
- `guard.py` and `quick_scan.py` can write SARIF with CWE numbers
- A lead can be accepted with `fixsafe-ignore` and a reason. New exceptions stay visible
- Mapped the checklist to the OWASP Top 10:2025, API Security, LLM and MASVS lists
- The skill now speaks to engineers and to people who do not code, each in a fitting way

## 2.2.1 (28 December 2026)

- Fixed: `guard.py` stopped with an error on Windows when the skill and the project were on different drives
- The installers and all tests now also run on Windows and macOS after every change

## 2.2.0 (28 December 2026)

- New name: FixSafe, before this app-security-guard. The installer removes the old copy
- Published the first benchmark results with an AI tool

## 2.1.0 (28 December 2026)

- Each fix now leaves a lasting test in the project. `attack_test.py` runs them for projects without a test tool
- Added `guard.py`, a quick look at only what changed
- Added a benchmark with 6 small apps and 23 hidden mistakes
- Added Razorpay and UPI checks
- Added four scanner rules

## 2.0.0 (28 December 2026)

- Added a checklist of 80 numbered checks. Each one needs a result, including "can't verify"
- Added `check_audit.py`, which finds skipped checks, wrong totals and lines that do not exist in a report
- Added iOS, privacy, running cost and owner-only checks
- Added eight scanner rules. Test code now counts as low, and repeated leads are grouped
- Added a sample shop with a test that proves each attack before and after the fix
- Added plugin files for Claude Code and Codex
- Renamed `android.md` to `mobile-apps.md`

## 1.2.0

- Joined the separate `clean-edit` skill into this one

## 1.1.0

- Added clean editing rules and the duplicate file finder

## 1.0.0

- First version
