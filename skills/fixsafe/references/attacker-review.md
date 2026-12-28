# Attacker review

Do this after the area reviews. Reason from the code and test only on the user's own test copy.

## Ask as each attacker

| Attacker | Wants | Look at |
| --- | --- | --- |
| Automated scanner | Easy known holes | Open databases, exposed files, old frameworks, default logins |
| Curious user | Other people's data | Record IDs, exports, file links, extra fields |
| Fraudster | Free goods or credit | Price, coupons, trials, refunds, referrals, repeat webhooks |
| Account thief | Logged-in access | OTP, reset, sessions, OAuth, support process |
| Malicious app or page | Use of the victim's device | Deep links, exported components, CORS, CSRF, framing |
| Package or insider thief | Keys and builds | CI, tokens, old staff, extensions, agent config |

## Build attack paths

For the three most valuable assets, write a short path:

`way in -> weakness 1 -> weakness 2 -> damage`

Mark each step Confirmed, Likely or Needs checking, with file and line. Describe the path clearly enough to fix. Do not write ready-made attack tools or instructions for use against other systems.

Then find the single fix that breaks the most paths, and put it first.

## Questions that find logic flaws

- What if this step is skipped, repeated, reversed or run twice at once?
- What if the number is negative, zero, huge or in another currency?
- What if the user changes account, role or device halfway?
- What if the outside service is slow, down or lying?
- What does the app do when the check itself fails?
- Which old route does the same job without the new check?
- If one key leaks, what can it reach?

## Severity

| Level | Meaning |
| --- | --- |
| Critical | Many users' data, admin control, money or live keys reachable with little effort |
| High | One user's data or account, or serious loss with some conditions |
| Medium | Limited harm, or needs an unusual condition |
| Low | Extra protection or tidy-up |

Base it on what is reachable in this app, not on the name of the flaw. When two reviewers would disagree, give the reason.
