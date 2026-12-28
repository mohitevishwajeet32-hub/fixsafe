<h1 align="center">FixSafe</h1>

<p align="center"><b>Security reviews for AI coding agents: find the hole, fix it in the right file, and keep it closed.</b></p>

<p align="center">
  <a href="https://github.com/mohitevishwajeet32-hub/fixsafe/actions/workflows/test.yml"><img alt="Tests" src="https://github.com/mohitevishwajeet32-hub/fixsafe/actions/workflows/test.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <img alt="Python 3.9 or newer" src="https://img.shields.io/badge/python-3.9%2B-blue">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-brightgreen">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#check-every-pull-request">CI</a> ·
  <a href="#coverage">Coverage</a> ·
  <a href="#evidence-and-limits">Evidence</a> ·
  <a href="#trust-and-privacy">Trust</a>
</p>

FixSafe is an open [Agent Skill](https://agentskills.io) and a set of small command-line tools. It gives Claude Code, Codex, Gemini CLI, Antigravity, Cursor, GitHub Copilot and other agents a repeatable way to review an application, repair what you approve and leave a regression test for every fix.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/images/proof-dark.png">
    <img alt="The same 8 attacks on a sample shop. Before: all 8 work. After: all 8 are blocked, and normal orders and payments still work." src=".github/images/proof-light.png" width="720">
  </picture>
</p>

## Install

```
npx skills add mohitevishwajeet32-hub/fixsafe
```

Then open your project in your agent and ask:

> Check my app's security. Don't change anything until I approve.

<details>
<summary><b>Claude Code or Codex plugin</b></summary>

```
/plugin marketplace add mohitevishwajeet32-hub/fixsafe
/plugin install fixsafe@fixsafe
```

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
<summary><b>Script for Windows, macOS and Linux, without Node.js</b></summary>

Clone or download this repository, then run one command inside it.

| System | All your projects | One project |
| --- | --- | --- |
| Windows | `powershell -ExecutionPolicy Bypass -File .\install.ps1` | add `-Project C:\my-app` |
| macOS or Linux | `./install.sh` | `./install.sh /path/to/my-app` |

The script copies the skill to `.agents/skills` and `.claude/skills`. Add `-Rules` on Windows, or `--rules` after the project path elsewhere, to also add a short block of editing rules to `AGENTS.md`, `CLAUDE.md` and `GEMINI.md`.

</details>

<details>
<summary><b>Any other agent</b></summary>

Copy `skills/fixsafe` into your project and say: "Read SKILL.md in fixsafe and follow it."

</details>

## How it works

| Stage | What happens | What you get |
| --- | --- | --- |
| **Map** | Finds users, data, money and every way into the app | A short summary to correct |
| **Review** | Gives each of 80 checks a result, with evidence | `AUDIT.md` |
| **Attack** | Joins small weaknesses into realistic attack paths | Findings ordered by damage |
| **Approve** | Waits for your decision | Nothing changes before it |
| **Fix** | Edits the file the app really loads, without copies such as `page_v2` | A small diff |
| **Prove** | Repeats the attack and checks normal use | A regression test for each fix |
| **Guard** | Checks later changes in seconds | A warning if protection disappears |

Things you can ask:

| Goal | Prompt |
| --- | --- |
| Full review | "Is this app ready to launch?" |
| One area | "Review only the authorization logic" or "Check my Supabase policies" |
| Repair | "Fix SEC-01 and SEC-03, then prove they are fixed" |
| Recent change | "Did my last change weaken security?" |
| Everyday edit | "Fix the login bug in the existing file" |

## Check every pull request

The guard compares a change with its base and reports only what is new: removed login, owner or signature checks, routes with no visible authorization, leaked keys, deleted security tests and risky code. It needs no AI model and no account.

```yaml
name: security
on: pull_request
permissions:
  contents: read
jobs:
  fixsafe:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0
      - uses: mohitevishwajeet32-hub/fixsafe@main # pin to a commit ID for production
```

The check fails on High or Critical leads and writes them to the job summary. Set `fail-on: none` to try it without blocking anyone. It also writes `fixsafe.sarif`, which GitHub code scanning and many other security tools can read.

On any other CI, run the script:

```
python skills/fixsafe/scripts/guard.py . --base origin/main --fail-on high --sarif fixsafe.sarif
```

If a lead is acceptable, say why on the line above it. The reason is required, and the guard shows each new exception once, so a reviewer sees it.

```js
// fixsafe-ignore: RAW_HTML the text is cleaned in renderMarkdown()
```

## Command-line tools

Python 3.9 or newer, no packages to install.

| Script | Purpose |
| --- | --- |
| `guard.py PROJECT` | Security effect of the latest changes. Add `--staged` or `--base REF` |
| `quick_scan.py PROJECT` | Leaked keys and risky code in the whole project. Add `--history` for Git history |
| `attack_test.py FILE` | Repeats saved attacks and normal requests against a test copy |
| `check_audit.py AUDIT.md` | Finds skipped checks, wrong totals and evidence that does not exist |
| `find_copies.py PROJECT` | Finds duplicate and leftover files |

They are in [`skills/fixsafe/scripts`](skills/fixsafe/scripts). The first two write SARIF with CWE numbers.

## Coverage

**Applications:** web apps, REST and GraphQL APIs, WebSockets, Android, iOS, React Native and Flutter.<br>
**Platforms:** Supabase, Firebase, SQL and MongoDB, Shopify, WordPress and WooCommerce.<br>
**Risks:** authorization and tenant isolation, sessions, injection, uploads, SSRF, payments and webhooks (with Razorpay and UPI), AI features and agents, supply chain, privacy and running cost.

The [80 checks](skills/fixsafe/references/checklist.md) are mapped to the OWASP Top 10:2025, API Security Top 10:2023, Top 10 for LLM Applications 2025 and MASVS. The map helps you write reports. It is not a certification or a claim of compliance.

## Evidence and limits

We publish what we measured, including results that do not flatter us.

| Test | Result |
| --- | --- |
| [Sample shop](examples/weak-shop), 8 attacks | 8 worked before the fixes, 0 after. Run `node examples/weak-shop/prove.js` |
| Guard on 145 real commits from 4 open-source projects | Quiet on 144 |
| Guard on 18 kinds of deliberate damage | Caught 10. It mostly missed business rules, which is why each fix leaves its own test |
| [Benchmark](benchmark), finding 23 planted mistakes | 23 with FixSafe, 23 without |
| Benchmark, regression tests left after fixing one app | 11 with FixSafe, 0 without |

**A current AI model already finds the mistakes in small apps when you ask it to.** In our test, FixSafe did not find more. What it added was a complete record, proof and tests that stay behind, for about 40% more tokens. These were single runs on small apps we wrote ourselves. Results on large codebases are not measured yet.

FixSafe lowers risk. It does not make an app unhackable and does not replace a professional penetration test for payments, health data or other sensitive systems.

## Trust and privacy

- **No telemetry, no server, no account.** The scripts never upload your code. Only `attack_test.py` uses the network, and it refuses any host except your own computer unless you name one. Your AI agent still sends code to its own provider.
- **Keys are masked** in every report.
- **Approval first.** The skill tells the agent to wait before changing code, and to ask separately before deleting data, rotating keys or deploying. Agents can make mistakes, so work in Git and review each diff.
- **Easy to inspect.** Plain Markdown and standard-library Python. All tests run on Windows, macOS and Linux for every change.
- **Authorized use only.** Review systems you own or have written permission to test.

Found a security problem in FixSafe? See [SECURITY.md](SECURITY.md).

## Alternatives

For deep audits with several agents, see [Cloudflare's security-audit-skill](https://github.com/cloudflare/security-audit-skill). For specialist security work, see [Trail of Bits' skills](https://github.com/trailofbits/skills). FixSafe also works beside CodeQL, Semgrep, Gitleaks and similar scanners, and uses them if they are already installed.

## Contributing

Missed problems and false alarms are the most useful reports. Start with [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in the [changelog](CHANGELOG.md).

## Credits

General guidance comes from OWASP, MITRE CWE, Android Developers, Supabase and Firebase. The phased audit was inspired by Mayank Shah's "5 Security Checks Before You Launch Your App" and [pre-launch-security-audit](https://github.com/mdnishath/pre-launch-security-audit) by Md Nishath Khandakar. The numbered checklist, the "can't verify" result and the owner's questions were inspired by "Lock It Before You Launch" by [@technovert.yogi](https://www.instagram.com/technovert.yogi). The text here is our own.

[MIT License](LICENSE)
