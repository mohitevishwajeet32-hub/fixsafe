# Packages, build, cloud and accounts

## Packages

- Confirm that each package an AI suggested exists, is the intended one and has a real history. AI tools invent names, and attackers register them.
- Commit the lockfile and install from it in CI.
- Wait 24 to 72 hours before taking ordinary new releases. Take urgent security fixes sooner after reading the advisory.
- Turn install scripts off where the project still works without them.
- Remove unused packages. Run the package manager's audit and check whether each flaw can really be reached.
- Do not run an automatic "fix all" upgrade without tests.

## Build and repository

- Give CI tokens the least access. Do not share secrets with builds from outside pull requests.
- Pin third-party CI actions to a full commit ID.
- Protect the main branch. Turn on secret scanning and push protection.
- Treat pull request titles, branch names and issue text as untrusted in scripts.
- Sign releases and record what was built from which commit.

## Cloud and hosting

- No public database, admin panel, cache or storage bucket without a clear reason.
- Separate test and live projects. Use short-lived, narrow keys.
- Serve only the build folder. Keep directory listing off.
- Containers: small image, not root, no secrets in layers.
- Log logins, refusals, admin actions and rule changes. Alert on spikes. Keep secrets out of logs.
- Encrypted backups in a separate account, with one real restore test.

## Domain and email

- Lock the domain, use two-step login at the registrar and turn on auto-renew.
- Delete the DNS record before deleting the service it points to.
- Set SPF, DKIM and DMARC.

## The user's own accounts

These need the user. Ask them to confirm:

- Passkeys or a hardware key on email, GitHub, npm, cloud, database, domain, Play Console and store accounts
- Recovery codes kept offline
- Unknown connected apps, browser extensions, old tokens and old team members removed
- No command pasted from a CAPTCHA, error page or stranger
