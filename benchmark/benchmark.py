#!/usr/bin/env python3
"""Measure how many hidden mistakes an AI tool finds in six small apps.

Usage:
  python benchmark.py prepare FOLDER    copy the apps, without the answers, and print the task
  python benchmark.py scan FOLDER       let quick_scan.py write the findings, as a baseline
  python benchmark.py score FOLDER      compare each app's FINDINGS.json with the answers
"""
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCAN = os.path.join(HERE, "..", "skills", "fixsafe", "scripts", "quick_scan.py")
NEAR = 4  # a finding may point a few lines away from the exact place
TASK = """Check this app for security problems. Do not change the app, and do not look outside this folder.
There is nobody to answer questions, so state what you assume and finish the review.
Write what you find to FINDINGS.json in this folder, as a list like this:
[{"file": "path/from/this/folder.js", "line": 12, "problem": "One sentence: what is wrong and what an attacker gains"}]
Use one entry for each separate problem. List only real problems, not general advice."""


def answers():
    with open(os.path.join(HERE, "answers.json"), encoding="utf-8") as f:
        return json.load(f)


def line_of(app, file, text):
    with open(os.path.join(HERE, "apps", app, file), encoding="utf-8") as f:
        lines = [n for n, l in enumerate(f, 1) if text in l]
    if len(lines) != 1:
        raise SystemExit("answers.json: %s/%s must contain %r once, not %d times" % (app, file, text, len(lines)))
    return lines[0]


def distance(app, item, finding):
    """Lines between a finding and an answer, or None if they do not match."""
    if not re.search(item["words"], str(finding.get("problem", "")), re.I):
        return None
    best = None
    for place in [item] + item.get("also", []):
        name = os.path.normpath(str(finding.get("file", ""))).replace(os.sep, "/").lstrip("/")
        if name != place["file"] and not name.endswith("/" + place["file"]):
            continue
        try:
            gap = abs(int(finding.get("line")) - line_of(app, place["file"], place["at"]))
        except (TypeError, ValueError):
            continue
        if gap <= place.get("near", item.get("near", NEAR)) and (best is None or gap < best):
            best = gap
    return best


def match(app, items, findings):
    """Pair findings with mistakes. A finding counts only for the mistake nearest to it."""
    near = []
    for f in findings:
        gaps = {i: d for i, item in enumerate(items) for d in [distance(app, item, f)] if d is not None}
        near.append({i for i, d in gaps.items() if d == min(gaps.values())})
    owner = {}

    def place(i, seen):
        for n, options in enumerate(near):
            if i in options and n not in seen:
                seen.add(n)
                if n not in owner or place(owner[n], seen):
                    owner[n] = i
                    return True
        return False

    for i in range(len(items)):
        place(i, set())
    return owner


def score(folder):
    total = {"found": 0, "mistakes": 0, "false": 0, "safe": 0, "other": 0, "missing": 0}
    for app, key in answers().items():
        path = os.path.join(folder, app, "FINDINGS.json")
        try:
            with open(path, encoding="utf-8-sig") as f:
                findings = json.load(f)
            if not isinstance(findings, list) or not all(isinstance(x, dict) for x in findings):
                raise ValueError("it must be a list of entries")
        except (OSError, ValueError) as e:
            print("%s: no usable FINDINGS.json (%s)" % (app, e))
            findings = []
            total["missing"] += 1
        owner = match(app, key["mistakes"], findings)
        found = {key["mistakes"][i]["id"] for i in owner.values()}
        rest = [f for n, f in enumerate(findings) if n not in owner]
        # A second finding about a real mistake is a repeat, not a false alarm.
        repeat = [f for f in rest if any(distance(app, m, f) is not None for m in key["mistakes"])]
        rest = [f for f in rest if f not in repeat]
        wrong = [f for f in rest if any(distance(app, s, f) is not None for s in key["safe"])]
        other = [f for f in rest if f not in wrong]
        missed = [m["id"] for m in key["mistakes"] if m["id"] not in found]
        print("%s: found %d of %d" % (app, len(found), len(key["mistakes"])))
        if missed:
            print("  missed: " + ", ".join(missed))
        for f in wrong:
            print("  false alarm: %s:%s %s" % (f.get("file"), f.get("line"), str(f.get("problem"))[:110]))
        for f in other:
            print("  check by hand: %s:%s %s" % (f.get("file"), f.get("line"), str(f.get("problem"))[:110]))
        for name, n in (("found", len(found)), ("mistakes", len(key["mistakes"])), ("false", len(wrong)), ("safe", len(key["safe"])), ("other", len(other))):
            total[name] += n
    print("\nFound %(found)d of %(mistakes)d mistakes. False alarms on safe code: %(false)d. To check by hand: %(other)d." % total)
    if total["missing"]:
        print("%d apps have no usable result, so do not publish this score." % total["missing"])
    return 1 if total["missing"] else 0


def prepare(folder):
    if os.path.exists(folder) and os.listdir(folder):
        raise SystemExit("Choose a new or empty folder")
    if os.path.commonpath([os.path.realpath(folder), os.path.realpath(os.path.join(HERE, ".."))]) == os.path.realpath(os.path.join(HERE, "..")):
        raise SystemExit("Choose a folder outside this repository, so the AI cannot read the answers")
    for app in answers():
        shutil.copytree(os.path.join(HERE, "apps", app), os.path.join(folder, app))
    print("Copied. Open each app folder on its own in your AI tool, in a new chat, and send this:\n\n" + TASK)
    return 0


def scan(folder):
    for app in answers():
        out = subprocess.run([sys.executable, SCAN, os.path.join(folder, app), "--json"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
        leads = [{"file": f["file"], "line": f["line"], "problem": f["title"] + ". " + f["hint"]} for f in json.loads(out)["findings"]]
        with open(os.path.join(folder, app, "FINDINGS.json"), "w", encoding="utf-8") as f:
            json.dump(leads, f, indent=2)
    return 0


if __name__ == "__main__":
    jobs = {"prepare": prepare, "scan": scan, "score": score}
    if len(sys.argv) != 3 or sys.argv[1] not in jobs:
        print(__doc__.strip(), file=sys.stderr)
        sys.exit(2)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(jobs[sys.argv[1]](sys.argv[2]))
