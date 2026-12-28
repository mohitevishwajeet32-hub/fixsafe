#!/usr/bin/env python3
"""Quick security look at what just changed in a Git project. Read-only, no network calls.

It reports only new problems, not old ones: risky new lines, new routes with no
visible login check, protection that was removed, security tests that were
removed or skipped, and new files that look like copies.

Usage: python guard.py PROJECT [--staged | --base REF] [--json] [--fail-on LEVEL]
Exit codes: 0 finished, 1 lead at or above --fail-on, 2 could not check
"""
import argparse
import collections
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import find_copies  # noqa: E402
import quick_scan  # noqa: E402
from quick_scan import DEV_PATH, IGNORE, JS, LEVELS, TEST_PATH, redact  # noqa: E402

SHOW = 10
CODE = quick_scan.CODE | {".sql", ".rules"}
MARK = "fixsafe:"
ROUTE = [
    (JS, re.compile(r"\b(?:app|server|fastify|api|\w*[Rr]outer|\w*[Rr]outes?)\.(?:get|post|put|patch|delete|all)\s*\(\s*[\"'`](/[^\"'`]*)")),
    (JS, re.compile(r"^\s*export\s+(?:async\s+)?(?:function|const)\s+(GET|POST|PUT|PATCH|DELETE)\b")),
    ({".py"}, re.compile(r"^\s*@\w+\.(?:route|get|post|put|patch|delete)\s*\(\s*[\"'](/[^\"']*)")),
]
# Pages that are normally open to everyone
OPEN = re.compile(r"(?i)^/?$|/(?:log-?in|log-?out|sign-?(?:in|up|out)|register|health\w*|ping|robots\.txt|favicon\.ico)/?$")
CHECK = re.compile(
    r"(?i)auth|session|current_?user|req\.user|login_?required|(?:require|check|verify|ensure|assert|validate|is|has|get)_?"
    r"(?:user|login|role|admin|owner|permission|access|signature|token)|permission|signature|clerk|guard|protect")
WHOLE_FILE = re.compile(r"(?i)\.use\s*\((?!\s*[\"'`])[^)\n]*(?:" + CHECK.pattern[4:] + ")")
# Pieces of code that protect something. Counted before and after the change.
PROTECTS = [
    ("login or role check", re.compile(r"\b(?:require|check|verify|ensure|assert|validate)_?(?:auth\w*|user|login|role|admin|owner|permissions?|access|session|token)\b|\blogin_required\b|\bpermission_classes\b|\bis_?(?:admin|staff|owner|authenticated|logged_?in|authorized)\b"
                                       r"|,\s*\w*(?:auth|current_?user)\w*\s*,", re.I)),
    ("owner check", re.compile(r"\b(?:user|owner|account|tenant|team|customer|company|org|organi[sz]ation|workspace|shop)_?id\b[\"']?\s*(?:[!=]==?|=|,|:)\s*(?:(?:req|request|user|session|current_?user|auth|ctx|me)\b|\$\d|\?|%s|:\w)"
                               r"|\bauth\.uid\(\)", re.I)),
    ("payment or webhook signature check", re.compile(r"\btimingSafeEqual\b|\bcompare_digest\b|\bconstructEvent\b|\b(?:verify|valid|validate|check)_?\w*signature\b"
                                                   r"|[!=]==?\s*(?:process\.env\.|os\.environ\W+)\w*(?:SECRET|TOKEN|KEY)", re.I)),
    ("request limit", re.compile(r"\brate_?limit\w*\b|\bthrottle\w*\b|\blimit\s*:\s*[\"']\d+\s*[kmg]?b\b", re.I)),
    ("row security", re.compile(r"enable\s+row\s+level\s+security|\bcreate\s+policy\b", re.I)),
    ("refusal of a visitor", re.compile(r"\b(?:status|sendStatus|abort|HTTPException|status_code)\W{1,3}40[13]\b|\b(?:Forbidden|Unauthorized|PermissionDenied)\w*\s*\(", re.I)),
    ("safe cookie setting", re.compile(r"\bhttp_?only\b\W{1,3}true|\bCOOKIE_(?:SECURE|HTTPONLY)\b\s*=\s*True", re.I)),
    ("expiry check", re.compile(r"\bexp(?:ires?|iry)?_?(?:at|on|date)?\b\s*[<>]", re.I)),
    ("output cleaning", re.compile(r"\bDOMPurify\b|\bsanitize\w*\s*\(", re.I)),
    ("CSRF or header protection", re.compile(r"\bcsrf\w*\b|\bhelmet\s*\(", re.I)),
]
SKIPPED = re.compile(r"\b(?:it|test|describe)\.(?:skip|todo)\b|\bx(?:it|test|describe)\s*\(|@(?:unittest\.|pytest\.mark\.)skip|@(?:Ignore|Disabled)\b|\bt\.Skip\(")
IMPORT = re.compile(r"^\s*(?:import\b|from\b|(?:const|let|var)\b.*\brequire\s*\(|using\b|//|#|\*|/\*|--)")


class NoGit(Exception):
    pass


class Change:
    """One changed file: its lines that are new and the lines that were removed."""
    def __init__(self, path):
        self.path, self.added, self.removed = path, {}, []
        self.new = self.deleted = False


def git(root, *args, check=True):
    try:
        r = subprocess.run(["git", "-C", root, "-c", "core.quotepath=off", *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise NoGit(str(e))
    if r.returncode and check:
        raise NoGit(r.stderr.decode("utf-8", "replace").strip() or "Git failed")
    return r.stdout.decode("utf-8", "replace") if not r.returncode else None


def read_diff(text):
    changes, now, old, line = {}, None, "", 0
    left_old = left_new = 0
    for row in text.split("\n"):
        if left_old or left_new:  # inside a block, so "--- x" is a removed line and not a header
            if row.startswith("+"):
                now.added[line] = row[1:].rstrip("\r")
                line, left_new = line + 1, left_new - 1
            elif row.startswith("-"):
                now.removed.append(row[1:].rstrip("\r"))
                left_old -= 1
            continue
        if row.startswith("--- "):
            old = row[4:].rstrip("\t")
        elif row.startswith("+++ "):
            new = row[4:].rstrip("\t")
            path = (old if new == "/dev/null" else new)[2:]
            now = changes.setdefault(path, Change(path))
            now.new, now.deleted = old == "/dev/null", new == "/dev/null"
        else:
            m = re.match(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", row)
            if m and now:
                left_old, line, left_new = int(m.group(1) or 1), int(m.group(2)), int(m.group(3) or 1)
    return changes


class Guard:
    def __init__(self, project, staged=False, base=None):
        self.root = os.path.realpath(project)
        self.staged = staged
        git(self.root, "rev-parse", "--git-dir")
        has_commit = git(self.root, "rev-parse", "--verify", "-q", "HEAD", check=False) is not None
        if base:
            self.old = git(self.root, "merge-base", "--end-of-options", base, "HEAD").strip()
        else:  # the empty tree, when nothing was committed yet
            self.old = "HEAD" if has_commit else git(self.root, "hash-object", "-t", "tree", "--stdin").strip()
        options = ["--unified=0", "--no-color", "--no-ext-diff", "--no-textconv", "--relative", "--src-prefix=a/", "--dst-prefix=b/", "-M"]
        self.changes = read_diff(git(self.root, "diff", *options, *(["--cached"] if staged else []), self.old, "--"))
        if not staged:
            for path in git(self.root, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
                if path and not os.path.islink(os.path.join(self.root, path)):
                    c = self.changes[path] = Change(path)
                    c.new = True
                    c.added = dict(enumerate(self.read(path).splitlines(), 1))
        ours = os.path.join(quick_scan.SELF_DIR, "")
        skill = re.compile(r"(?:^|/)skills/fixsafe/")
        self.changes = {p: c for p, c in self.changes.items() 
                        if not os.path.join(self.root, *p.split("/")).startswith(ours) and not skill.search(p)}
        self.scan = quick_scan.Scan(self.root)

    def read(self, path):
        if self.staged:
            return git(self.root, "show", ":./" + path, check=False) or ""
        try:
            full = os.path.join(self.root, path)
            if os.path.getsize(full) > quick_scan.MAX_BYTES:
                return ""
            with open(full, encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    def run(self):
        self.leads = []
        self.risky_lines()
        for c in self.changes.values():
            if not c.deleted and not TEST_PATH.search(c.path):
                self.new_routes(c)
        self.lost_protection()
        self.lost_tests()
        self.copies()
        self.new_ignores()
        self.leads.sort(key=lambda f: (-LEVELS.index(f["level"]), f["file"], f["line"]))
        return self.leads

    def add(self, rule, level, path, line, title, hint, text=""):
        c = self.changes.get(path)
        if line and self.scan.is_ignored(rule, path, line):
            return
        # A removed line cannot hold a comment, so any new line in that file may give the reason.
        if rule == "PROTECTION_REMOVED" and c and any(m.group(1) == rule for l in c.added.values() for m in IGNORE.finditer(l)):
            return
        self.leads.append({"rule": rule, "level": level, "file": path, "line": line, "title": title, "hint": hint, "text": redact(text)})

    def risky_lines(self):
        """The normal scanner rules, but only for new lines."""
        scan = self.scan
        for path, c in self.changes.items():
            name = os.path.basename(path)
            ext = ".env" if name.startswith(".env") else os.path.splitext(name)[1].lower()
            if not c.deleted and (ext in quick_scan.TEXT_EXT or name == "Dockerfile"):
                scan.check_file(path, name, ext, self.read(path))
        paths, sql = [], []
        for full, rel in scan.walk():
            paths.append(rel)
            if rel.lower().endswith(".sql"):
                sql.append((rel, self.read(rel)))
        scan.check_tables(sql)
        scan.check_project(set(paths))
        for f in scan.findings:
            c = self.changes.get(f["file"])
            if c and (f["line"] in c.added or (f["line"] == 0 and c.new)):
                self.leads.append(f)

    def new_routes(self, c):
        ext = os.path.splitext(c.path)[1].lower()
        patterns = [rx for exts, rx in ROUTE if ext in exts]
        if not patterns:
            return
        lines = self.read(c.path).splitlines()
        found = [(n, m.group(1)) for n, l in enumerate(lines) for rx in patterns for m in [rx.search(l)] if m]
        if any(WHOLE_FILE.search(l) for l in lines):
            return
        for i, (n, route) in enumerate(found):
            if n + 1 not in c.added or OPEN.search(route):
                continue
            end = min(found[i + 1][0] if i + 1 < len(found) else len(lines), n + 40)
            block = lines[n:end]
            up = n - 1
            while up >= 0 and lines[up].lstrip().startswith("@"):  # decorators above the route
                block.append(lines[up])
                up -= 1
            # The address itself does not count, so /session needs a check too
            text = "\n".join(l for l in block if not re.match(r"\s*(?://|#)", l)).replace(route, "", 1)
            if not CHECK.search(text):
                self.add("NEW_ROUTE", "medium", c.path, n + 1, "New route with no login or signature check in sight: " + route,
                         "Add a server check, or confirm that it is public or protected somewhere else.")

    def lost_protection(self):
        before, after, where = collections.Counter(), collections.Counter(), {}
        for c in self.changes.values():
            if os.path.splitext(c.path)[1].lower() not in CODE or TEST_PATH.search(c.path) or DEV_PATH.search(c.path):
                continue
            for kind, rx in PROTECTS:
                for l in c.removed:
                    for m in rx.finditer("" if IMPORT.search(l) else l):
                        key = (kind, re.sub(r"\s+", " ", m.group(0)).lower())
                        before[key] += 1
                        where.setdefault(key, (c, l))
                for l in c.added.values():
                    for m in rx.finditer("" if IMPORT.search(l) else l):
                        after[(kind, re.sub(r"\s+", " ", m.group(0)).lower())] += 1
        kinds = collections.Counter()
        for (kind, _), n in before.items():
            kinds[kind] += n
        for (kind, _), n in after.items():
            kinds[kind] -= n
        for kind, n in kinds.items():
            if n > 0:  # moved or renamed checks balance out
                key = max((k for k in before if k[0] == kind), key=lambda k: before[k] - after[k])
                c, text = where[key]
                self.add("PROTECTION_REMOVED", "high", c.path, 0, "Removed: " + kind,
                         "Put it back, or show what protects this now.", text)

    def lost_tests(self):
        for c in self.changes.values():
            if c.path.endswith("security-tests.json"):
                names = []
                for text in (git(self.root, "show", "%s:./%s" % (self.old, c.path), check=False), "" if c.deleted else self.read(c.path)):
                    try:
                        names.append({t.get("name") for t in json.loads(text or "{}").get("tests", [])})
                    except (ValueError, AttributeError):
                        names.append(set())
                gone = names[0] - names[1]
                if gone:
                    self.add("SECURITY_TEST_REMOVED", "high", c.path, 0, "Security test removed: " + ", ".join(sorted(map(str, gone))[:3]),
                             "Put it back. If it fails, fix the app and not the test.")
                continue
            marks = lambda ls: {l.split(MARK, 1)[1].strip(" */") for l in ls if MARK in l}
            gone = marks(c.removed) - {m for o in self.changes.values() for m in marks(o.added.values())}
            if gone:
                self.add("SECURITY_TEST_REMOVED", "high", c.path, 0, "Security test removed: " + ", ".join(sorted(gone)[:3]),
                         "Put it back. If it fails, fix the app and not the test.")
            elif not c.deleted and MARK in self.read(c.path):
                for n, l in c.added.items():
                    if SKIPPED.search(l):
                        self.add("SECURITY_TEST_SKIPPED", "high", c.path, n, "Security test switched off", "Turn it on again and fix the app.", l)

    def new_ignores(self):
        """A warning that was switched off is shown once, so nobody can hide a problem quietly."""
        for c in self.changes.values():
            if os.path.splitext(c.path)[1].lower() in (".md", ".mdc", ".txt"):
                continue
            for n, l in c.added.items():
                for m in IGNORE.finditer(l):
                    self.leads.append({"rule": "NEW_IGNORE", "level": "low", "file": c.path, "line": n, "title": "A warning was accepted: " + m.group(1),
                                       "hint": "A person should agree with the reason.", "text": redact(l)})

    def copies(self):
        every = {p: "" for p in (git(self.root, "ls-files") or "").splitlines()}
        every.update({p: "" for p, c in self.changes.items() if not c.deleted})
        for copy, twin in find_copies.by_name(every):
            c = self.changes.get(copy)
            if c and c.new and not any(part in find_copies.SKIP for part in copy.split("/")):
                self.add("NEW_COPY", "medium", copy, 0, "New file looks like a copy" + (" of " + twin if twin else ""),
                         "Move the change into the file the app loads and remove this one.")


def main():
    ap = argparse.ArgumentParser(description="Quick security look at what just changed")
    ap.add_argument("project")
    which = ap.add_mutually_exclusive_group()
    which.add_argument("--staged", action="store_true", help="only what is ready to commit")
    which.add_argument("--base", help="everything since this branch, for example origin/main")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--sarif", metavar="FILE", help="also write a SARIF report for code scanning tools")
    ap.add_argument("--fail-on", choices=LEVELS, help="exit 1 if a lead of this level or higher exists")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not os.path.isdir(a.project):
        print("Not a folder: " + a.project, file=sys.stderr)
        return 2
    try:
        g = Guard(a.project, a.staged, a.base)
        leads = g.run()
    except NoGit as e:
        print("Could not check: %s\nThe guard compares versions with Git. Without Git, use quick_scan.py." % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"changed_files": len(g.changes), "leads": leads}, indent=2))
    else:
        print("Guard: %d changed files, %s." % (len(g.changes), "%d lead%s" % (len(leads), "" if len(leads) == 1 else "s") if leads else "no new problem seen"))
        for f in leads[:SHOW]:
            print("- %s: %s (`%s`)" % (f["level"].upper(), f["title"], f["file"] + (":%d" % f["line"] if f["line"] else "")))
            if f["text"]:
                print("  Found: `%s`" % f["text"].replace("`", "'"))
            print("  Next: " + f["hint"])
        if len(leads) > SHOW:
            print("- and %d more. Use --json for all." % (len(leads) - SHOW))
        print("This is a quick look at new changes, not a full review.")
    if a.sarif:
        quick_scan.write_sarif(a.sarif, leads, "FixSafe guard", git(g.root, "rev-parse", "--show-prefix").strip())
    if a.fail_on and any(LEVELS.index(f["level"]) >= LEVELS.index(a.fail_on) for f in leads):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
