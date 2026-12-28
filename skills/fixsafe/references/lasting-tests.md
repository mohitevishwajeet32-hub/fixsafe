# Keep fixes fixed

A later edit, often by an AI, can quietly open an old hole again. So each fix leaves a small test in the user's project, and each later change gets a quick look.

## Leave a test for every fix

Write the test before the fix, watch it fail, then fix and watch it pass. A test that never failed proves nothing.

Every test has two halves:

- **Attack:** the wrong person or wrong value is refused
- **Normal use:** the right person still succeeds

Without the second half, an app that is broken for everyone would pass.

### If the project has tests

Use its own test tool and folder. Add one marker line, so the guard notices if the test disappears:

```js
// fixsafe: ACC-1 customers see only their own orders
test("another customer cannot open the order", async () => {
  const order = await placeOrder(customerA);
  assert.equal((await openOrder(customerA, order.id)).status, 200);
  assert.equal((await openOrder(customerB, order.id)).status, 404);
});
```

The marker is `fixsafe:` with the check ID from `references/checklist.md` and what it protects. In other languages, use that language's comment sign.

### If the project has no tests

Create one `security-tests.json` in the project. It works with any app that has a web API, in any language.

```json
{
  "base_url": "http://127.0.0.1:3000",
  "users": {
    "A": { "Authorization": "Bearer ${TEST_USER_A}" },
    "B": { "Authorization": "Bearer ${TEST_USER_B}" }
  },
  "tests": [
    { "name": "A adds a note", "kind": "normal", "check": "ACC-1", "as": "A",
      "request": "POST /notes", "body": { "title": "x" }, "status": 201, "save": { "note": "id" } },
    { "name": "B opens A's note", "kind": "attack", "check": "ACC-1", "as": "B",
      "request": "GET /notes/{{note}}", "status": [403, 404] }
  ]
}
```

Start the test copy, then run this from the skill folder:

```
python scripts/attack_test.py /path/to/security-tests.json
```

- `users` holds the headers of each test account. `${NAME}` is read from the environment, so no login is stored in the file. Leave out `as` for a visitor.
- `save` keeps a value from a reply for later tests, such as `id` or `items.0.id`.
- Say what to expect with `status`, `contains` or `not_contains`. After an attack that changes something, add a normal test that reads the data and shows it did not change.
- A plain text `body` is sent as it is, which is useful for broken messages.

The tests really send their requests, so use a test copy with test accounts. The tool refuses any other computer unless `--allow-host` names it. Never point it at the live app.

For Supabase, run the local version and send both the `apikey` and `Authorization` headers.

### What cannot be tested this way

Some fixes live in a dashboard, a key or a phone screen. Write a short manual check in the report instead, and mark the fix "Changed, not verified" until someone has done it.

## If a security test fails later

The app is wrong until proven otherwise. Fix the app. Never delete, skip or loosen the test to get a green result. If the rule itself changed, for example orders are now shared inside a team, ask the user first.

## Quick look after each change

In a Git project, run this from the skill folder after editing:

```
python scripts/guard.py /path/to/project
```

It looks only at what changed: risky new lines, new routes with no visible login check, protection that was removed, security tests that were removed or skipped, and new copies of files. Add `--staged` for what is ready to commit, or `--base origin/main` for a whole branch.

Open each lead before acting. A route may be public on purpose or protected in another file. Fix leads that you caused. Tell the user about the others. No leads means only that nothing obvious was seen.

To stop risky changes automatically, the user can add this to their build checks. Offer it, and add it only if they agree:

```
python guard.py . --base origin/main --fail-on high
```

If a lead is acceptable, the user can accept it with a comment on the line above it: `fixsafe-ignore: RULE_NAME reason`. Never add this comment yourself without asking. The guard shows each new one, so it is seen in review. Deleted security tests cannot be accepted this way.
