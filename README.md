<h1 align="center">FixSafe</h1>

<p align="center"><b>A skill that makes your AI coding tool check your app like an attacker, fix what you approve, and make sure the hole stays closed.</b></p>

<p align="center">
  <a href="https://github.com/mohitevishwajeet32-hub/fixsafe/actions/workflows/test.yml"><img alt="Tests" src="https://github.com/mohitevishwajeet32-hub/fixsafe/actions/workflows/test.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-blue"></a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/images/proof-dark.png">
    <img alt="The same 8 attacks on a sample shop. Before: all 8 work. After: all 8 are blocked, and normal orders and payments still work." src=".github/images/proof-light.png" width="760">
  </picture>
</p>

```
npx skills add mohitevishwajeet32-hub/fixsafe
```

Then open your project in your AI tool and say:

> Check my app's security. Don't change anything until I approve.

It works with Claude Code, Codex, Gemini CLI, Antigravity, Cursor, GitHub Copilot and other tools that read skills. You do not need to know how to code.

## What it does

1. **Learns your app:** users, data, money and every way in
2. **Runs 80 checks** and gives each one a result, so nothing is skipped quietly
3. **Thinks like an attacker** and joins small gaps into real attacks
4. **Reports in plain words** and waits for your yes
5. **Fixes the real file,** then repeats the attack to show that it fails
6. **Leaves a small test** in your project, so you notice if a later AI edit opens the hole again
7. **Tells you what only you can do,** such as replacing a leaked key

It covers websites, APIs, Android and iOS apps, Supabase, Firebase, payments including Razorpay and UPI, Shopify, WordPress, WooCommerce and AI features.

It also works on everyday edits. AI tools often leave `page_v2`, `new_login` and `final_fixed` behind and then edit the wrong one. This skill makes the AI find the file your app really loads, edit it there and remove its own leftovers.

## A quick look after every change

A full check takes time, so you will not run it every day. The guard looks only at what just changed in your Git project. For example, if an AI edit drops a login check, it says:

```
- HIGH: Removed: login or role check (`src/routes.js`)
  Found: `app.get("/orders", requireUser, (req, res) => {`
  Next: Put it back, or show what protects this now.
```

It also points out new routes with no visible login check, leaked keys, deleted security tests and copies such as `login_v2.js`. Ask "Did my last change break security?", or run it yourself:

```
python skills/fixsafe/scripts/guard.py /path/to/project
```

We replayed 145 real commits from four open-source projects through it. It stayed quiet on 144 of them, so it should not bother you often. We also broke sample code on purpose in 18 new ways, and it caught 10. It mostly missed business rules, such as a maximum quantity, which is why each fix also leaves its own test.

## See the proof yourself

[`examples/weak-shop`](examples/weak-shop) has a small shop with common mistakes, the same shop after the review, and the [full report](examples/weak-shop/AUDIT.md). The attacks are also saved in [`security-tests.json`](examples/weak-shop/security-tests.json) as an example of lasting tests. With Node.js 18 or newer:

```
node examples/weak-shop/prove.js
```

The security scanner alone found only 1 problem in that shop. The review found 9. Scanners are good at leaked keys and risky code, but they cannot tell that customer B should not see customer A's order.

This is one small teaching example, not a promise about your app.

## Things you can ask

| You want | Say |
| --- | --- |
| A full check | "Is my app safe to launch?" |
| One area | "Check only my login" or "Review my Supabase rules" |
| Fixes | "Fix SEC-01 and SEC-03, then prove they are fixed" |
| A quick look | "Did my last change break security?" |
| A clean edit | "Fix the login bug. Edit the existing file, no copies" |
| A tidy project | "Find duplicate files. Show me which one is used before deleting" |
| A professional finish | "Make this app look professional, not vibe coded" |

## Other ways to install

<details>
<summary><b>Claude Code or Codex plugin</b></summary>

Claude Code:

```
/plugin marketplace add mohitevishwajeet32-hub/fixsafe
/plugin install fixsafe@fixsafe
```

Codex:

```
codex plugin marketplace add mohitevishwajeet32-hub/fixsafe
codex plugin add fixsafe@fixsafe
```

</details>

<details>
<summary><b>Gemini CLI</b></summary>

```
gemini skills install https://github.com/mohitevishwajeet32-hub/fixsafe --path skills/fixsafe
```

</details>

<details>
<summary><b>Download and run the installer (no Node.js needed)</b></summary>

Choose **Code > Download ZIP** on GitHub, unzip it and run one command inside the folder.

| System | All your projects | One project |
| --- | --- | --- |
| Windows (PowerShell) | `powershell -ExecutionPolicy Bypass -File .\install.ps1` | add `-Project C:\my-app` |
| macOS or Linux | `./install.sh` | `./install.sh /path/to/my-app` |

It copies the skill to `.agents/skills` and `.claude/skills`, where the tools look for it.

To keep the editing rules always on in one project, add `-Rules` on Windows, or `--rules` after the project path on macOS and Linux. This adds a short block to `AGENTS.md`, `CLAUDE.md` and `GEMINI.md`. Your own text stays.

</details>

<details>
<summary><b>Any other AI tool</b></summary>

Put `skills/fixsafe` in your project and say: "Read SKILL.md in fixsafe and follow it."

</details>

## Tools for developers

These need Python 3.9 or newer and nothing else. They hide any key they find, and they do not send your code anywhere. Only the last one uses the network: it sends test requests to the test copy of your app.

```
python skills/fixsafe/scripts/quick_scan.py /path/to/project --history
python skills/fixsafe/scripts/find_copies.py /path/to/project
python skills/fixsafe/scripts/check_audit.py /path/to/project/AUDIT.md
python skills/fixsafe/scripts/attack_test.py /path/to/project/security-tests.json
```

The first looks for leaked keys and risky code, the second for duplicate files, the third for gaps in an audit report, and the last one repeats saved attacks against a test copy. Add `--fail-on critical` to the first one to stop a build.

## Questions

**Does it make my app 100% secure?** No. Nothing can. It finds common and serious mistakes and lowers the risk. If your app handles payments or sensitive data at scale, also get a human security test.

**Will it change my code without asking?** The skill tells the AI to wait for your approval. AI tools can make mistakes, so keep your project in Git and review each change.

**Does it send my code anywhere?** The skill has no server, and its scripts do not upload anything. Your AI tool still sends code to its own provider, as it always does.

**Can I use it on someone else's website?** Only with their written permission.

**How long does it take?** It depends on the size of the app and on your AI tool. For a quick answer, ask for one area.

**Is there something for bigger teams?** Yes. Look at [Cloudflare's security-audit-skill](https://github.com/cloudflare/security-audit-skill) for deep audits with several agents, and [Trail of Bits' skills](https://github.com/trailofbits/skills) for security specialists.

## Benchmark

[`benchmark`](benchmark) has 6 small apps with 23 hidden mistakes, and safe code that only looks risky. Here is our first result, with Claude Sonnet and one run each:

| | Without FixSafe | With FixSafe |
| --- | --- | --- |
| Mistakes found | 23 of 23 | 23 of 23 |
| Fixed app, hidden checks passed | 12 of 12 | 12 of 12 |
| Lasting security tests left in that app | 0 | 11 |
| Written report with all 80 checks | No | Yes |

**Finding and fixing were ties.** A modern AI already finds mistakes in apps this small when you ask it to. FixSafe's difference in this test was what stayed behind: proof, a report, and tests that notice if a hole opens again. It also used about 40% more tokens. [Details and limits](benchmark/README.md)

## Help improve it

See [CONTRIBUTING.md](CONTRIBUTING.md). A missed problem or a false alarm is the most useful thing you can report. For a security problem in this repo, follow [SECURITY.md](SECURITY.md).

## Credits

General guidance comes from OWASP, MITRE CWE, Android Developers, Supabase and Firebase. The idea of a phased audit was inspired by Mayank Shah's "5 Security Checks Before You Launch Your App" and [pre-launch-security-audit](https://github.com/mdnishath/pre-launch-security-audit) by Md Nishath Khandakar. The numbered checklist, the "can't verify" result and the owner's questions were inspired by "Lock It Before You Launch" by [@technovert.yogi](https://www.instagram.com/technovert.yogi). The text here is our own.

[MIT licence](LICENSE)
