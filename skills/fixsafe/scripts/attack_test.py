#!/usr/bin/env python3
"""Run saved attack tests against a test copy of an app. Standard library only.

Each attack must be refused and each normal request must still work, so an old
hole is noticed if it opens again. The format is in references/lasting-tests.md.

Usage: python attack_test.py security-tests.json [--base-url URL] [--allow-host HOST]
Exit codes: 0 all as expected, 1 an attack worked or normal use broke, 2 could not run
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

LOCAL = {"localhost", "127.0.0.1", "::1"}


class Problem(Exception):
    """The tests could not run, so nothing was proved."""


class NoReply(Problem):
    """The app did not answer."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


# No proxy, so test logins never leave for another server.
OPENER = urllib.request.build_opener(NoRedirect, urllib.request.ProxyHandler({}))


def env(text):
    def value(m):
        if not os.environ.get(m.group(1)):
            raise Problem("Set the environment variable %s first" % m.group(1))
        return os.environ[m.group(1)]
    return re.sub(r"\$\{(\w+)\}", value, str(text))


def fill(value, saved):
    """Put values saved from earlier replies in place of {{name}}."""
    if isinstance(value, dict):
        return {k: fill(v, saved) for k, v in value.items()}
    if isinstance(value, list):
        return [fill(v, saved) for v in value]
    if not isinstance(value, str):
        return value
    for name in re.findall(r"\{\{(\w+)\}\}", value):
        if name not in saved:
            raise Problem("Nothing was saved as {{%s}}. The test that saves it must run first and pass" % name)
    whole = re.fullmatch(r"\{\{(\w+)\}\}", value)
    return saved[whole.group(1)] if whole else re.sub(r"\{\{(\w+)\}\}", lambda m: str(saved[m.group(1)]), value)


def pick(data, path):
    for part in path.split("."):
        try:
            data = data[int(part)] if isinstance(data, list) else data[part]
        except (KeyError, IndexError, ValueError, TypeError):
            raise Problem('The reply has no "%s" to save' % path)
    return data


def check_file(plan):
    tests = plan.get("tests") if isinstance(plan, dict) else None
    if not isinstance(tests, list) or not tests:
        raise Problem('The file needs a "tests" list')
    for t in tests:
        name = t.get("name")
        if not name or t.get("kind") not in ("attack", "normal"):
            raise Problem('Each test needs a "name" and a "kind", which is attack or normal')
        if not re.fullmatch(r"(GET|POST|PUT|PATCH|DELETE) /\S*", t.get("request", "")):
            raise Problem('%s: "request" must look like "GET /orders/1"' % name)
        if not t.get("status") and not t.get("contains") and not t.get("not_contains"):
            raise Problem("%s: say what to expect with status, contains or not_contains" % name)
        if t.get("as") and t["as"] not in plan.get("users", {}):
            raise Problem("%s: unknown user %s" % (name, t["as"]))
    if not any(t["kind"] == "normal" for t in tests):
        raise Problem("Add at least one normal test. Without it, a broken app that refuses everyone would pass")
    return tests


def send(base, users, test, saved):
    method, path = test["request"].split(" ", 1)
    headers = {k: env(v) for k, v in {**users.get(test.get("as"), {}), **test.get("headers", {})}.items()}
    body = test.get("body")
    if body is not None:
        body = fill(body, saved)
        if not isinstance(body, str):  # plain text is sent as it is, to test broken messages
            body = json.dumps(body)
        body = body.encode("utf-8")
        headers.setdefault("Content-Type", "application/json")
    request = urllib.request.Request(base + fill(path, saved), data=body, headers=headers, method=method)
    try:
        with OPENER.open(request, timeout=15) as r:
            return r.status, r.read(1_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(1_000_000).decode("utf-8", "replace")
    except (OSError, ValueError) as e:
        raise NoReply("No reply from the app: %s" % getattr(e, "reason", e))


def judge(test, status, text):
    """Return what went wrong, or an empty string."""
    want = test.get("status")
    want = want if isinstance(want, list) else [want] if want else []
    if want and status not in want:
        return "got status %d, expected %s" % (status, " or ".join(map(str, want)))
    if not want and status >= 500:
        return "the server failed with status %d" % status
    for part in test.get("not_contains", []):
        if part in text:
            return 'the reply contains "%s"' % part
    for part in test.get("contains", []):
        if part not in text:
            return 'the reply does not contain "%s"' % part
    return ""


def main():
    ap = argparse.ArgumentParser(description="Run saved attack tests against a test copy")
    ap.add_argument("file")
    ap.add_argument("--base-url", help="address of the test copy, instead of the one in the file")
    ap.add_argument("--allow-host", help="allow one test server that is not on this computer")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    done = bad = 0
    try:
        try:
            with open(a.file, encoding="utf-8") as f:
                plan = json.load(f)
        except (OSError, ValueError) as e:
            raise Problem("Cannot read %s: %s" % (a.file, e))
        tests = check_file(plan)
        base = (a.base_url or plan.get("base_url") or "").rstrip("/")
        host = urllib.parse.urlsplit(base).hostname
        if not base.startswith(("http://", "https://")) or not host:
            raise Problem("Give the address of the test copy, such as http://127.0.0.1:3000")
        if host not in LOCAL and host != a.allow_host:
            raise Problem("%s is not on this computer. If it is your own test server, and not the live app, add --allow-host %s" % (host, host))
        saved = {}
        for t in tests:
            try:
                status, text = send(base, plan.get("users", {}), t, saved)
                wrong = judge(t, status, text)
            except NoReply:
                if not done:
                    raise
                wrong = "the app stopped replying. It may have crashed"
            done += 1
            if not wrong and t.get("save"):
                try:
                    data = json.loads(text)
                except ValueError:
                    raise Problem("%s: the reply is not JSON, so nothing can be saved" % t["name"])
                for name, path in t["save"].items():
                    saved[name] = pick(data, path)
            bad += bool(wrong)
            good = "blocked" if t["kind"] == "attack" else "works"
            print("%s  %s%s" % ("OK  " if not wrong else "FAIL", t["name"], ": " + (wrong or good)))
    except Problem as e:
        print("Could not finish: %s" % e, file=sys.stderr)
        return 1 if bad else 2
    print("\n%d of %d as expected." % (len(tests) - bad, len(tests)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
