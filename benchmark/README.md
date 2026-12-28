# Benchmark

Six small apps with 23 mistakes that AI-built apps often have. They also contain 11 pieces of safe code that only look risky, to count false alarms.

| App | Built with | Mistakes |
| --- | --- | --- |
| notes-api | Express, PostgreSQL | 4 |
| salon-booking | Next.js, Supabase | 4 |
| invoice-tool | Flask, SQLite | 4 |
| tv-remote | Android, Kotlin | 3 |
| course-store | Express, Razorpay | 3 |
| help-bot | Express, an AI model | 5 |

These apps are unsafe on purpose. Never publish them.

## Run it

1. `python benchmark/benchmark.py prepare /path/to/new-folder` copies the apps without the answers and prints a task.
2. Open each app folder on its own in your AI tool, in a new chat, and send the task. For a run with the skill, install it first and add "Use the fixsafe skill" to the task. For a run without it, make sure it is not installed.
3. `python benchmark/benchmark.py score /path/to/new-folder` shows what was found, missed and wrongly reported.

A finding counts if it names the right file, a line close to the mistake and the right kind of problem. Read the "check by hand" list too, because it can hold real extra problems or a correct finding in unusual words.

## Results

| Tool | Found | False alarms on safe code |
| --- | --- | --- |
| `quick_scan.py` alone, no AI | 10 of 23 | 2 |
| Claude Sonnet without the skill, 1 run | 23 of 23 | 0 |
| Claude Sonnet with the skill, 1 run | 23 of 23 | 0 |

**This is a tie.** When a modern AI is asked to look for security problems in an app this small, it finds these mistakes with or without the skill. So this benchmark does not show that the skill finds more. With the skill, the reviews also listed two extra weak points: no limit on guessing gift card codes, and a login cookie that never expires. Harder and larger apps are needed. Ideas are welcome.

### Fixing, not only finding

In a second test, both were asked to check and fix `invoice-tool`, with one run each. Twelve checks that neither had seen were then run on the result. The original app passed 5 of the 12.

| | Without the skill | With the skill |
| --- | --- | --- |
| Hidden checks passed | 12 of 12 | 12 of 12 |
| Lasting security tests left in the project | 0 | 11 |
| Do those tests fail on the old code? | - | Yes, 9 of 11 |
| Written report with a result for all 80 checks | No | Yes |
| Tokens used by the helper | about 87,000 | about 120,000 |

Both fixed the holes, so that was a tie too. The difference is what stays behind: with the skill, a later edit that opens a hole again is noticed. One run each is a small test, and the makers of the skill ran it. Date: 28 December 2026.

The scanner was improved after its first result here, which was 6 of 23. Its score is therefore not a fair test of the scanner. It shows what a scanner cannot see: who should be allowed to do what.

## Be fair

- Use the same AI model and settings with and without the skill.
- Run each version at least three times and publish every result, also the bad ones.
- The answers are public, so future AI models may have seen them. Treat very high scores with care.
- The apps were written by the makers of this skill, and they are small. A good score here does not prove a good score on a real app.
