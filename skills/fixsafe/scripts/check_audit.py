#!/usr/bin/env python3
"""Check that an audit report covers every item in the master checklist.

It finds skipped checks, missing evidence, files or lines that do not exist,
wrong totals and unmasked keys. It cannot judge whether a PASS is true.
Keep the report in the project's main folder, because paths are read from there.

Usage: python check_audit.py AUDIT.md
Exit codes: 0 complete, 1 problems found, 2 could not read
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from quick_scan import SECRETS  # noqa: E402

STATUS = r"(PASS|FAIL|N/A|CAN'T VERIFY)"


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            report = f.read().replace("\u2019", "'")
        with open(os.path.join(HERE, "..", "references", "checklist.md"), encoding="utf-8") as f:
            ids = re.findall(r"^- \*\*([A-Z]{3}-\d+)\*\*", f.read(), re.M)
    except OSError as e:
        print(e, file=sys.stderr)
        return 2
    problems, counts = [], {}
    lines = report.splitlines()
    results = {}
    for n, line in enumerate(lines):
        m = re.match(r"^[\s#|*-]*([A-Z]{3}-\d+)\b[^A-Za-z0-9]*(.*)$", line)
        if m and m.group(1) in ids:
            s = re.search(r"(?<![A-Z])" + STATUS + r"(?![A-Z])", m.group(2))
            if s:
                if m.group(1) in results:
                    problems.append("%s has more than one result" % m.group(1))
                results[m.group(1)] = (s.group(1), n)
    missing = [i for i in ids if i not in results]
    if missing:
        problems.append("No result for: " + ", ".join(missing))
    starts = sorted(n for _, n in results.values()) + [len(lines)]
    for i, (status, n) in results.items():
        counts[status] = counts.get(status, 0) + 1
        end = next(s for s in starts if s > n)
        block = "\n".join(lines[n:end])
        if status == "FAIL" and not re.search(r"\b(Critical|High|Medium|Low)\b", block):
            problems.append("%s failed but has no severity" % i)
        if status in ("PASS", "FAIL") and not re.search(r"[\w)\]]\.\w{1,10}\b|\btest", block):
            problems.append("%s has no evidence, such as a file name or test" % i)
        if status in ("N/A", "CAN'T VERIFY") and not re.search(r"\w{2,}", block.split(status, 1)[1]):
            problems.append("%s has no reason" % i)
    base = os.path.dirname(os.path.abspath(sys.argv[1]))
    for path, line in sorted(set(re.findall(r"`([^`\n]+?\.\w+):(\d+)(?:-\d+)?`", report))):
        try:
            with open(os.path.join(base, path), encoding="utf-8", errors="replace") as f:
                if not 1 <= int(line) <= len(f.read().splitlines()):
                    problems.append("%s has no line %s" % (path, line))
        except OSError:
            problems.append("File not found: %s" % path)
    names = {"passed": "PASS", "failed": "FAIL", "not applicable": "N/A", "can't verify": "CAN'T VERIFY"}
    for said, name in re.findall(r"(\d+) (passed|failed|not applicable|can't verify)\b", report):
        if int(said) != counts.get(names[name], 0):
            problems.append("The report says %s %s, but the list has %d" % (said, name, counts.get(names[name], 0)))
    table = re.search(r"^\| *Critical *\| *High *\| *Medium *\| *Low *\|\s*\n\|[ |:-]+\|\s*\n\| *(\d+) *\| *(\d+) *\| *(\d+) *\| *(\d+)", report, re.M)
    if table:
        for level, said in zip(("Critical", "High", "Medium", "Low"), table.groups()):
            real = len(re.findall(r"^\W*Severity:\W*" + level, report, re.M))
            if int(said) != real:
                problems.append("The report says %s %s findings, but lists %d" % (said, level, real))
    for name, rx in SECRETS:
        if rx.search(report):
            problems.append("The report shows a full secret (%s). Mask it now" % name)
    print("Checks: %d of %d. %s" % (len(results), len(ids), ", ".join("%d %s" % (counts[k], k) for k in sorted(counts))))
    for p in problems:
        print("- " + p)
    print("Report is complete." if not problems else "Report is not complete.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
