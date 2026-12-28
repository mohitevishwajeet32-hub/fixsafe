# Security review: [app name]

Date: [date] | Version or commit: [id] | Reviewed by: [AI tool], not a human security tester

> Private: this lists weak points. Do not publish it.

## Result

**[Blocked / Launch with listed risks / No blocking issues found in what was checked]**

[Two or three sentences: the biggest risk, what it means for users, what to do first.]

| Critical | High | Medium | Low |
| --- | --- | --- | --- |
| 0 | 0 | 0 | 0 |

Checks: [n] passed, [n] failed, [n] not applicable, [n] can't verify

## Assumptions and skipped areas

[Stack, what was assumed, what was skipped and why]

## Check results

One line for every ID in `references/checklist.md`. Use PASS, FAIL, N/A or CAN'T VERIFY.

| ID | Status | Evidence or reason | Places checked |
| --- | --- | --- | --- |
| KEY-1 | | `file:line`, test name or reason | |

## Findings

### [SEC-01] [Plain title] (from [check ID])

- **Severity:** [level], because [reason]
- **Reference:** [CWE number and OWASP category, for example CWE-639, A01:2025]
- **Certainty:** Confirmed / Likely / Needs checking
- **Where:** `file:line`
- **What an attacker gains:** [one or two sentences]
- **Evidence:** [what the code or test shows, with secrets masked]
- **Fix:** [root cause and change]
- **How to prove the fix:** [test: attack fails, normal use works]
- **Status:** Open / Approved / Fixed and verified / Changed, not verified / Risk accepted by [name]

## Attack paths

1. [way in] -> [weakness] -> [damage]. Broken by fixing [IDs].

## Fix plan

| Group | IDs | Changes app behaviour? | Needs you? |
| --- | --- | --- | --- |
| Fix now | | | |
| Fix before launch | | | |
| Improve later | | | |

## Repeat on the live app

1. [Exact step for each key, setting or data change]

## Only you can do

- [ ] [Replace key X at provider Y]
- [ ] [Turn on two-step login for Z]

## Next review

[Before the next big release, after adding payments, uploads or AI, or in three months]

This review finds common and serious mistakes. It is not a professional penetration test. Get a human security review before handling payments or sensitive data at scale.
