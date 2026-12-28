# Websites, APIs and servers

Follow untrusted input from where it enters to where it is used. Input includes headers, cookies, file names, webhook bodies, stored text and AI output.

| Weak point | What to look for | Root fix |
| --- | --- | --- |
| Cross-site scripting | Raw HTML output, unsafe markdown, `innerHTML` | Framework escaping, a maintained sanitizer, Content Security Policy |
| SQL or NoSQL injection | Queries built by joining text; request objects passed as filters | Parameters, typed schemas, allow-lists for sort and column names |
| Command, code or template injection | Shell calls, `eval`, templates from users | Library calls with separate arguments; no user templates |
| Unsafe deserialization | `pickle`, unsafe YAML, native object loading | Plain JSON with a strict schema |
| Server-side request forgery | Server fetches a user's URL | Allow-list hosts; check the resolved address and every redirect; block internal ranges |
| Path traversal | User text in file paths | Generated IDs; confirm the final path stays in the folder |
| File upload | Trusting extension or type header | Check content, limit size, rename, separate storage domain |
| Cross-site request forgery | Cookie login with no token or origin check | SameSite cookies plus CSRF tokens |
| CORS | Any origin with credentials; origin copied back | Exact allow-list |
| Open redirect | `next` or `return` accepts any URL | Relative paths or an allow-list |
| Missing headers | No CSP, HSTS, `nosniff`, `frame-ancestors` | Set them once in middleware. Try the Content Security Policy in report-only mode first |

## Often missed

- **Race conditions:** two requests at once on coupons, balance, stock, likes or OTP. Use a transaction, a lock or a unique constraint.
- **Failing open:** a `catch` that continues after a failed permission or payment check. Deny on error.
- **Caching:** private responses need `Cache-Control: no-store`. Check CDN rules.
- **GraphQL:** limit depth, cost and batching. Check permission in each resolver.
- **WebSockets:** check login, origin and permission for each message.
- **Webhooks:** verify the signature on the raw body, check the time and ignore repeats.
- **Resource use:** body limits, timeouts, page limits and safe patterns.
- **Rate limits:** store counters in a shared place such as Redis or the database, because memory resets and is not shared between servers. Take the client address from the trusted proxy. The first value in `X-Forwarded-For` can be faked.
- **Bots:** add a challenge to public signup, contact and waitlist forms, and verify its result on the server.
- **Half-finished work:** if payment succeeds but saving fails, the app must recover or undo it.
- **Polling:** repeated requests should slow down, stop in the background and end when the screen closes.
- **Exposed extras:** source maps, `.git`, backups, debug pages, API docs, old versions.
- **Error pages:** generic message plus a reference number; details only in private logs.
- **Framework flaws:** compare installed versions with current official advisories. Do not rely on memory for "latest safe version".

Server-side frameworks blur client and server. Treat Next.js server actions and route handlers as public endpoints, and check login inside each one instead of trusting page middleware alone.
