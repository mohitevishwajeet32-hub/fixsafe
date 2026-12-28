# Access and login

Login proves who someone is. Permission decides what they may do. AI-written apps often build the first and forget the second, so spend the most time here.

## Permission matrix

List every route, server action and database function. For each, record: login needed, role needed, where ownership is checked, and the file and line.

| Test | Must happen |
| --- | --- |
| No login | Refused on private routes |
| User A uses user B's record ID | Refused for read, edit, delete, export and file download |
| Normal user calls an admin route directly | Refused by the server |
| User sends extra fields such as `role`, `price`, `user_id` | Ignored or refused |
| Removed or downgraded user | Loses access immediately or within a short, known time |

Check nested records, bulk actions, search, exports, file links and background jobs. They are commonly missed.

Fix pattern: take the user ID from the verified session, never from the request, and put it in the query itself. Deny by default through shared middleware, then recheck ownership close to the data.

## Login and sessions

- Prefer a proven login provider over custom code.
- Offer passkeys or two-step login. Require it for admins.
- Limit login, signup, OTP and reset attempts per account **and** per IP address.
- Reset links: random, single use, stored hashed, 15 minutes or less, and they end old sessions.
- Same message and similar timing whether or not an account exists.
- Tokens: fixed algorithm, signature verified, issuer, audience and expiry checked. Decoding is not verifying.
- Cookies: `HttpOnly`, `Secure`, `SameSite`, narrow domain.
- New session ID after login. Logout ends the session on the server.
- Ask for login again before payouts, password, email or security changes. This limits stolen sessions, which passkeys do not stop.
- OAuth: exact redirect addresses, `state` and PKCE. Link accounts only through a verified email.
- No default, test or shared admin accounts.
- Tokens in `localStorage` can be read by any script on the page. Report it, and move them only with approval, because the change touches the whole login.
- Teams: check membership in the current team on every request, also right after someone is removed.
