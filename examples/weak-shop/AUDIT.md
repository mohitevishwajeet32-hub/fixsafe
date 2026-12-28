# Security review: weak-shop example

Date: 28 December 2026 | Version: `before.js` | Reviewed by: Claude, following FixSafe, not a human security tester

> Real reports are private, because they list weak points. This one is public because the shop is only a teaching example.

## Result

**Blocked**

Anyone can mark an order as paid without paying, and anyone can read every customer's order without logging in. Fix those two first, then the price.

| Critical | High | Medium | Low |
| --- | --- | --- | --- |
| 3 | 4 | 1 | 1 |

Checks: 9 passed, 19 failed, 49 not applicable, 3 can't verify

## Assumptions and skipped areas

A small Node.js API with orders kept in memory. No packages, website, phone app, real database, files or AI. The login and the product list are stand-ins. The owner was not available for questions, so live settings are marked can't verify.

The scanner found only one lead, the CORS setting. It cannot see missing ownership or price checks. Those came from reading the code and were proved with `node prove.js`.

## Check results

This is the state before any fix.

| ID | Status | Evidence or reason | Places checked |
| --- | --- | --- | --- |
| KEY-1 | N/A | No browser or phone code | |
| KEY-2 | FAIL | High. Login tokens are written in `before.js:4` | `before.js` |
| KEY-3 | FAIL | High. Same cause as KEY-2, `before.js:4` | `before.js` |
| KEY-4 | PASS | `before.js` writes no logs | `before.js` |
| KEY-5 | N/A | No secret files | |
| LOG-1 | FAIL | Critical. The admin route has no login check, `before.js:37` | All 4 routes |
| LOG-2 | FAIL | High. Fixed tokens instead of a login, `before.js:4` | `before.js` |
| LOG-3 | N/A | No reset or verify links | |
| LOG-4 | N/A | No login route to guess against | |
| LOG-5 | FAIL | High. Tokens never expire, `before.js:4` | `before.js` |
| LOG-6 | N/A | No page scripts | |
| LOG-7 | N/A | No social login | |
| LOG-8 | N/A | No account settings | |
| ACC-1 | FAIL | High. Order found by number only, `before.js:22` | `GET /orders/:id` |
| ACC-2 | FAIL | High. The body can set `status` and `userId`, `before.js:27` | `POST /orders` |
| ACC-3 | FAIL | Critical. `before.js:37` | `GET /admin/orders` |
| ACC-4 | N/A | No paid plans | |
| ACC-5 | N/A | One shop only | |
| ACC-6 | PASS | No test or debug routes in `before.js` | All 4 routes |
| DAT-1 | N/A | No database | |
| DAT-2 | FAIL | Low. Orders count 1, 2, 3 in `before.js:27`, so ACC-1 is easy to abuse | `POST /orders` |
| DAT-3 | N/A | No files | |
| DAT-4 | N/A | No database | |
| DAT-5 | N/A | No database rules | |
| DAT-6 | N/A | No views or buckets | |
| DAT-7 | PASS | Orders change in one step in memory, `before.js:27` | `POST /orders`, `POST /webhook` |
| INP-1 | FAIL | Critical. Quantity and price are not checked, `before.js:27` | `POST /orders`, `POST /webhook` |
| INP-2 | N/A | JSON only, no pages | |
| INP-3 | N/A | No uploads | |
| INP-4 | N/A | The server fetches no links | |
| INP-5 | N/A | No redirects | |
| INP-6 | PASS | Input reaches no shell, template or file in `before.js` | All 4 routes |
| INP-7 | FAIL | High. A broken message stops the server, `before.js:26` and `before.js:32` | `POST /orders`, `POST /webhook` |
| INP-8 | N/A | Orders are only in memory | |
| API-1 | FAIL | Medium. No limit on requests or message size, `before.js:14` | All 4 routes |
| API-2 | FAIL | Low. Any site is allowed, `before.js:8`. Tokens are sent by hand, so the harm is limited | All replies |
| API-3 | N/A | No public form | |
| API-4 | FAIL | Medium. The order list has no maximum, `before.js:37` | `GET /admin/orders` |
| API-5 | N/A | No cookie login | |
| API-6 | FAIL | Critical. No signature check, `before.js:31` | `POST /webhook` |
| API-7 | N/A | No GraphQL, WebSocket or old version | |
| API-8 | CAN'T VERIFY | Depends on the hosting cache. Look at the live reply headers | |
| PAY-1 | FAIL | Critical. The price comes from the customer, `before.js:27` | `POST /orders` |
| PAY-2 | FAIL | Critical. `before.js:34` | `POST /webhook` |
| PAY-3 | N/A | No refunds or subscriptions yet | |
| PAY-4 | N/A | No payment key in use | |
| PAY-5 | N/A | No coupons or credits | |
| PAY-6 | N/A | No checkout page | |
| PAY-7 | N/A | No checkout page | |
| PAY-8 | N/A | No Shopify or WordPress | |
| AIX-1 | N/A | No AI features | |
| AIX-2 | N/A | No AI features | |
| AIX-3 | N/A | No AI features | |
| AIX-4 | N/A | No AI features | |
| AIX-5 | N/A | No AI features | |
| SUP-1 | N/A | No packages | |
| SUP-2 | N/A | No packages | |
| SUP-3 | PASS | No hidden instructions or install scripts beside `before.js` | Example folder |
| SUP-4 | N/A | No pages | |
| SUP-5 | N/A | No build | |
| GOL-1 | FAIL | Low. No security headers, `before.js:8` | All replies |
| GOL-2 | PASS | No debug mode in `before.js` | `before.js` |
| GOL-3 | PASS | No API documentation route in `before.js` | All 4 routes |
| GOL-4 | PASS | `before.js` serves no files | All 4 routes |
| GOL-5 | FAIL | Low. Payments and refused requests are not recorded, `before.js:31` | All 4 routes |
| COS-1 | N/A | No app that could poll | |
| COS-2 | N/A | No loops, jobs or paid services | |
| COS-3 | PASS | `find_copies.py` reports no copies | Example folder |
| PRI-1 | CAN'T VERIFY | Addresses are stored. Ask the owner for the privacy policy | |
| PRI-2 | N/A | No tracking | |
| PRI-3 | CAN'T VERIFY | No delete route. Ask how customers remove their data | |
| MOB-1 | N/A | No phone app | |
| MOB-2 | N/A | No phone app | |
| MOB-3 | N/A | No phone app | |
| MOB-4 | N/A | No phone app | |
| MOB-5 | N/A | No phone app | |
| MOB-6 | N/A | No phone app | |
| MOB-7 | N/A | No phone app | |
| MOB-8 | N/A | No phone app | |
| MOB-9 | N/A | No phone app | |

## Findings

### [SEC-01] A fake payment message marks an order as paid (from API-6, PAY-2)

- **Severity:** Critical, because anyone can take goods without paying
- **Certainty:** Confirmed
- **Where:** `before.js:31`
- **What an attacker gains:** any order marked as paid, for free
- **Evidence:** `prove.js`, "Send a fake payment message"
- **Fix:** verify the provider's signature, match the amount and handle each event once
- **How to prove the fix:** the fake message is refused and a signed one still works
- **Status:** Fixed and verified

### [SEC-02] The admin order list is open to everyone (from LOG-1, ACC-3)

- **Severity:** Critical, because it exposes every customer's address
- **Certainty:** Confirmed
- **Where:** `before.js:37`
- **What an attacker gains:** all orders and addresses in one request, without an account
- **Evidence:** `prove.js`, "Read all orders without login" and "Read all orders as a normal customer"
- **Fix:** check the admin role on the server
- **How to prove the fix:** a visitor and a normal customer are refused
- **Status:** Fixed and verified

### [SEC-03] The customer chooses the price (from PAY-1, INP-1)

- **Severity:** Critical, because it loses money on every order
- **Certainty:** Confirmed
- **Where:** `before.js:27`
- **What an attacker gains:** a 5,000 TV for 1, or a negative total
- **Evidence:** `prove.js`, "Buy a 5,000 TV for 1" and "Order a negative quantity"
- **Fix:** take the price from the server's product list and allow only whole quantities from 1 to 20
- **How to prove the fix:** a changed price has no effect, and a negative quantity is refused
- **Status:** Fixed and verified

### [SEC-04] Customers can read each other's orders (from ACC-1, DAT-2)

- **Severity:** High, because it needs only an account and a changed number
- **Certainty:** Confirmed
- **Where:** `before.js:22`
- **What an attacker gains:** names of products, totals and addresses of other customers
- **Evidence:** `prove.js`, "Read another customer's order and address"
- **Fix:** find the order by number and owner together
- **How to prove the fix:** customer B gets "Not found", and customer A still sees the order
- **Status:** Fixed and verified

### [SEC-05] Customers can mark their own order as paid (from ACC-2)

- **Severity:** High, because extra fields in the message are saved
- **Certainty:** Confirmed
- **Where:** `before.js:27`
- **What an attacker gains:** a paid order, or an order placed in another customer's name
- **Evidence:** `prove.js`, "Mark my own order as paid"
- **Fix:** accept only the product and quantity
- **How to prove the fix:** the extra fields have no effect
- **Status:** Fixed and verified

### [SEC-06] One broken message stops the shop (from INP-7)

- **Severity:** High, because the payment route needs no login
- **Certainty:** Confirmed
- **Where:** `before.js:26` and `before.js:32`
- **What an attacker gains:** the shop goes offline for everyone
- **Evidence:** `prove.js`, "Crash the server with a broken message"
- **Fix:** refuse broken messages and catch errors in one place
- **How to prove the fix:** the reply is an error and the server keeps running
- **Status:** Fixed and verified

### [SEC-07] Login is a stand-in (from KEY-2, KEY-3, LOG-2, LOG-5)

- **Severity:** High, because short fixed tokens can be guessed and never expire
- **Certainty:** Confirmed
- **Where:** `before.js:4`
- **What an attacker gains:** any customer's account
- **Evidence:** two tokens of two letters each are written in the code
- **Fix:** use a trusted login provider
- **How to prove the fix:** old, changed and expired tokens are refused
- **Status:** Open. It is also open in `after.js`, because a real login needs a provider the owner must choose

### [SEC-08] No limits (from API-1, API-4)

- **Severity:** Medium
- **Certainty:** Confirmed
- **Where:** `before.js:14` and `before.js:37`
- **What an attacker gains:** a slow or full server
- **Evidence:** no request, size or list limit in the code
- **Fix:** limit message size, requests per customer and list length
- **How to prove the fix:** a message that is too large and one request too many are refused
- **Status:** Partly done. Message size is limited in `after.js`, but not tested. The rest is open

### [SEC-09] Small protections are missing (from API-2, GOL-1, GOL-5)

- **Severity:** Low
- **Certainty:** Confirmed
- **Where:** `before.js:8`
- **What an attacker gains:** little alone, but attacks are harder to notice
- **Evidence:** any site is allowed, no security headers, no record of payments
- **Fix:** remove the open CORS setting, add headers and record payments and refusals
- **How to prove the fix:** check the reply headers and the log
- **Status:** Partly done. CORS and one header are fixed in `after.js`. The log is open

## Attack paths

1. Read the admin list (SEC-02) -> pick any order number -> send a fake payment message (SEC-01) -> goods leave without payment. Broken by fixing either one.
2. Guess a token (SEC-07) -> read the customer's orders (SEC-04). Fixing SEC-04 limits the damage to one account at a time. SEC-07 must still be fixed.

## Fix plan

| Group | IDs | Changes app behaviour? | Needs you? |
| --- | --- | --- | --- |
| Fix now | SEC-01 to SEC-06 | Only for wrong requests | Payment provider's signing secret |
| Fix before launch | SEC-07, SEC-08 | Yes, customers log in properly | Choose a login provider |
| Improve later | SEC-09 | No | No |

## Repeat on the live app

1. Set `WEBHOOK_SECRET` on the live server from the payment provider's dashboard. The app refuses to start without it.
2. Send the provider's test event and check that it is accepted.

## Only you can do

- [ ] Choose a login provider
- [ ] Turn on two-step login for hosting, email and payments
- [ ] Publish a privacy policy and a refund policy

## Next review

After the real login is added, because it changes who can reach what.

This review finds common and serious mistakes. It is not a professional penetration test. Get a human security review before handling payments or sensitive data at scale.
