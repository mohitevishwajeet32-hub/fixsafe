# Master checklist

Use this for every full audit, so nothing is skipped by accident. Copy each ID into the report with one status:

| Status | Use it when |
| --- | --- |
| PASS | You saw the protection in code or in a test. Name the file |
| FAIL | The protection is missing or broken. Give severity, evidence and fix |
| N/A | The app does not have this feature. Say why once per area |
| CAN'T VERIFY | It depends on a live setting, a dashboard or something you could not run. Say what would settle it. Never write PASS here |

For a check that covers many places, list every route, table or file you looked at.

## Standards

Use this table to name the matching category in a report. It is a guide, not a claim of compliance.

| Area | OWASP Top 10:2025 | API Security 2023 | Other |
| --- | --- | --- | --- |
| KEY | A04, A07 | API8 | MASVS-STORAGE |
| LOG | A07 | API2 | MASVS-AUTH |
| ACC | A01 | API1, API3, API5 | MASVS-AUTH |
| DAT | A01, A02, A05 | API1 | |
| INP | A01 (SSRF, redirects), A05, A10 | API7 | |
| API | A01, A02, A06 | API3, API4, API6, API8, API9 | |
| PAY | A06, A08 | API6, API10 | |
| AIX | A05, A06 | API4 | LLM01, LLM02, LLM05, LLM06, LLM07, LLM08, LLM10 |
| SUP | A03, A08 | | |
| GOL | A02, A09 | API8, API9 | |
| COS | A06 | API4 | |
| PRI | A01, A02 | | MASVS-PRIVACY |
| MOB | A01, A04, A07 | | MASVS-STORAGE, NETWORK, PLATFORM, CODE, RESILIENCE |

LLM codes are from the OWASP Top 10 for LLM Applications 2025.

## KEY: Secrets

- **KEY-1** No private key reaches the browser, phone app or built files
- **KEY-2** No secret in the current code or in Git history
- **KEY-3** Secrets load from the environment or a secret manager, with separate test and live keys
- **KEY-4** No secret or token in logs, errors or analytics
- **KEY-5** Secret files are ignored by Git

## LOG: Login

- **LOG-1** Every private route, action and function checks the session on the server
- **LOG-2** Passwords use a trusted provider or a slow hash; no default or test password works
- **LOG-3** Reset and verify links are random, single use and expire; replies do not reveal who has an account
- **LOG-4** Login, signup, OTP and reset attempts are limited per account and per IP address
- **LOG-5** Tokens are verified, not only decoded; they expire, and logout ends them
- **LOG-6** Login tokens are not readable by page scripts, or the risk is reported
- **LOG-7** Social login uses exact redirect addresses and state checks
- **LOG-8** Sensitive changes ask for login again

## ACC: Permission

- **ACC-1** Each read, change, delete and export is limited to the owner or team
- **ACC-2** Users cannot set their own role, plan, credits, balance or verified status
- **ACC-3** Admin pages and APIs check the role on the server
- **ACC-4** Paid limits and features are enforced on the server
- **ACC-5** One team, shop or company cannot see another
- **ACC-6** Test pages, debug routes and temporary admin routes are off in the live app

## DAT: Database and files

- **DAT-1** Queries use parameters; database filters are typed and never a raw request body
- **DAT-2** Public IDs are hard to guess. Low severity if ACC-1 passes
- **DAT-3** Private files need permission and use short-lived links; users cannot overwrite each other's files
- **DAT-4** The database is not open to the internet and its address stays on the server
- **DAT-5** Supabase, Firebase or similar rules deny by default and check ownership
- **DAT-6** Views, functions and storage buckets cannot go around those rules
- **DAT-7** Actions that must happen together, or only once, are safe when run twice at the same time

## INP: Input

- **INP-1** Type, length and allowed values are checked on the server for each route
- **INP-2** User text cannot run as script in a page
- **INP-3** Uploads have limits, a real type check, new names and no way to run
- **INP-4** Server-side link fetching blocks internal addresses, also after redirects
- **INP-5** Redirect settings accept only the app's own paths
- **INP-6** Input never reaches a shell, template, file path or unsafe loader
- **INP-7** Errors show no internals, and a failed check denies access
- **INP-8** Half-finished actions, such as paid but not saved, roll back or recover

## API: Abuse and web rules

- **API-1** Costly or sensitive routes have shared rate limits that survive a restart and use a trusted client address
- **API-2** Only the app's own sites are allowed by CORS
- **API-3** Public forms resist bots
- **API-4** Replies contain only needed fields, and lists have a maximum size
- **API-5** Cookie logins are protected against forged requests
- **API-6** Webhooks verify the signature, reject failures and handle each event once
- **API-7** GraphQL, WebSocket and old API versions follow the same permission rules
- **API-8** Private replies are never stored in a shared cache

## PAY: Payments and stores

- **PAY-1** The server sets price, currency, quantity limits and discounts
- **PAY-2** Access is given only after a verified payment, once, to the right user
- **PAY-3** Failed renewals, refunds, cancellations, downgrades and disputes change access correctly
- **PAY-4** Live payment keys exist only on the live server
- **PAY-5** Trials, coupons, referrals and credits cannot be reused or spent twice
- **PAY-6** Price, renewal and cancellation are clear before paying
- **PAY-7** Checkout pages load only needed scripts, each with an owner
- **PAY-8** Shopify, WordPress or WooCommerce apps, plugins and staff access are reviewed

## AIX: AI features

- **AIX-1** Each user has limits on requests, size and cost, and total spending is capped
- **AIX-2** Untrusted text cannot trigger tools, reach private data or act without confirmation
- **AIX-3** Model output is escaped or validated and never run
- **AIX-4** No secret, private data or permission rule sits in a prompt
- **AIX-5** Chats, files and search indexes are separate for each user or team

## SUP: Packages and build

- **SUP-1** Known serious flaws in packages are checked for real reach and updated safely
- **SUP-2** A lockfile is committed, and new releases wait a few days
- **SUP-3** No hidden instructions, unsafe agent settings or suspicious install scripts
- **SUP-4** Outside scripts are needed and come from their official source
- **SUP-5** Build tokens are limited and third-party build steps are pinned

## GOL: Going live

- **GOL-1** Security headers are set, with the Content Security Policy tried in report-only mode first
- **GOL-2** Debug mode, verbose logs and public source maps are off or decided on purpose
- **GOL-3** API documentation and playgrounds are off or behind login
- **GOL-4** `.env`, `.git`, backups and database dumps cannot be downloaded
- **GOL-5** Failed logins, admin actions, permission changes and payments are recorded without private data

## COS: Cost and clean code

- **COS-1** Nothing polls the server without need; it stops in the background
- **COS-2** No endless loops, unlimited retries or scheduled jobs near paid services
- **COS-3** No duplicate or dead versions of the same feature

## PRI: Privacy

- **PRI-1** A privacy policy and terms match what the app really collects and shares
- **PRI-2** Tracking waits for consent where the law asks, and private fields are masked
- **PRI-3** Account deletion reaches the database, files and connected services

## MOB: Phone app

- **MOB-1** Login data uses Android Keystore or iOS Keychain protection
- **MOB-2** All traffic is encrypted, with no broad exceptions on Android or iOS
- **MOB-3** Links into the app are validated and cannot pay, delete or log in silently
- **MOB-4** In-app web pages load only trusted sites with little access to app code
- **MOB-5** Screens, services and receivers are closed to other apps unless needed
- **MOB-6** Permissions are few and asked for at the moment of use
- **MOB-7** Users can delete their account inside the app
- **MOB-8** The store build has no debug menu, private logs or private data in notifications
- **MOB-9** App integrity and purchases are checked on the server

## Only the owner can check

Send only the lines that fit the app, in one message. Ask yes or no questions. Never ask for a key.

**Always**

- Has a key or password ever been pasted into a chat, ticket or public place? Replace it.
- Is there a spending limit or alert on every paid service?
- Is the code public on GitHub, and is that on purpose?
- Is two-step login on for email, hosting, database, domain, GitHub and payments?
- Are test accounts and test data out of the live app?
- Can you go back to the previous version quickly?
- Will someone get an alert if the app breaks?
- Can old exports, ID documents and other unneeded personal data be deleted?

**If it applies**

- Login: using two test accounts, can A open, change or delete anything of B's? All attempts must fail.
- Database: are backups on, and has one been restored as a test? Does the provider's security page show warnings?
- Payments: is a refund policy published, and are tax invoices handled, such as GST in India?
- AI: how long does the AI provider keep the data?
- Domain: is it locked, with SPF, DKIM and DMARC set?
- Children: which age rules apply, such as India's DPDP Act or COPPA in the US?
- Marketing: can people unsubscribe, and did they agree to SMS or WhatsApp messages?
- Phone app: do the store privacy answers match the app, and can you make users update after a security fix?
