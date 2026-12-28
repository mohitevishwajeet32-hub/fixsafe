# Secrets and personal data

## Secrets

Anything sent to a browser or placed in an APK is public.

| Check | Safe result |
| --- | --- |
| Keys in code, comments, tests, config and build output | None; loaded from server environment or a secret manager |
| Public prefixes: `NEXT_PUBLIC_`, `VITE_`, `REACT_APP_`, `EXPO_PUBLIC_` | Hold only values meant to be public |
| `.env`, `*.pem`, `*.key`, keystores, service account files | Ignored by Git and never tracked |
| Git history | No live key in any old commit |
| Logs, errors and analytics | No keys, tokens or full request bodies |
| Test and live environments | Separate keys, each with minimum permissions |
| Paid services | Hard spending limit and alert |

Publishable payment keys, Firebase web config and Supabase publishable keys are designed to be public. They are safe only if server and database rules are correct, so check those rules instead of reporting the key itself.

**If a real key leaked:** 1) identify the key and every project that uses it, 2) create a new key, 3) update the server and publish, 4) cancel the old key and confirm the app still works, 5) check the usage log and the bill. If someone is already misusing it, cancel it first and accept the short outage. The user must do the provider steps.

## Personal data

Make a table: data type, where it enters, where it is stored, who can read it, where it is sent, when it is deleted.

- Collect only what a feature needs.
- Return only the fields a screen needs. Watch for whole database rows sent to the client.
- Hash passwords with Argon2id, scrypt or bcrypt. MD5 and plain SHA are too fast to be safe.
- Do not keep login tokens in `localStorage` if a secure, HttpOnly cookie is possible.
- Encrypt backups and sensitive files.
- Offer account deletion that also covers files, copies and third parties.
- Remove location data from uploaded photos.

## Privacy duties

Laws differ by country, and this is not legal advice.

- Link the privacy policy and terms at signup and in the footer. Name the data, purpose, sharing (including AI and analytics services), storage time and a contact.
- Load analytics, ad pixels and session recording only after consent where the law asks for it. Mask private fields in recordings.
- If children may use the app, check the age rules, such as India's DPDP Act or COPPA in the US.
- Send marketing only to people who agreed, with a way to stop it.
