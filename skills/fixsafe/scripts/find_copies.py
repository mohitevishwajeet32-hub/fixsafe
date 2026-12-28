#!/usr/bin/env python3
"""Find files that look like copies of each other. Read-only, no network calls.

Results are leads. Confirm which file the app really loads before deleting.

Usage: python find_copies.py PROJECT [--json] [--fail-on-found]
Exit codes: 0 finished, 1 leads found with --fail-on-found, 2 could not check
"""
import argparse
import collections
import json
import os
import re
import sys

SKIP = {".git", "node_modules", "vendor", "venv", ".venv", "__pycache__", ".gradle", ".idea", "Pods",
        "dist", "build", "out", ".next", ".nuxt", ".dart_tool", "coverage", ".cache", ".turbo", "target",
        ".agents", ".claude", ".cursor", ".gemini", ".codex", "generated"}
CODE = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro", ".py", ".php", ".rb", ".go",
        ".java", ".kt", ".cs", ".rs", ".dart", ".swift", ".html", ".css", ".scss", ".liquid"}
OTHER = {".xml", ".json", ".yml", ".yaml", ".toml", ".gradle", ".kts", ".md", ".sh", ".ps1"}
WORD = r"(?:v\d+|old|new|copy|backup|bak|final|fixed|fix|orig|original|temp|tmp|updated|improved|latest|deprecated|legacy)"
SUFFIX = re.compile(r"(?:(?:[-_. ]+" + WORD + r"\d*)+|\s*\(\d+\)|\s+copy(?:\s*\d+)?)$", re.I)
CAMEL = re.compile(r"(?<=[a-z0-9])(?:V\d+|Old|New|Copy|Backup|Final|Fixed|Updated|Legacy|Improved)$")
PREFIX = re.compile(r"^(?:old|new|copy[-_ ]of|backup|temp|tmp|fixed|updated)[-_. ]+", re.I)
BACKUP = re.compile(r"(?:\.(?:bak|old|orig|backup)|~)$", re.I)
MAX_BYTES = 1_000_000


def base_name(stem):
    """Name without 'this is another version' words, or None if it has none."""
    for rx in (SUFFIX, CAMEL, PREFIX):
        short = rx.sub("", stem)
        if short and short != stem:
            return base_name(short) or short
    return None


def load(root):
    files = {}
    for base, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for n in sorted(names):
            full = os.path.join(base, n)
            ext = os.path.splitext(BACKUP.sub("", n))[1].lower()
            if ext not in CODE | OTHER or os.path.islink(full):
                continue
            try:
                if os.path.getsize(full) <= MAX_BYTES:
                    with open(full, encoding="utf-8", errors="replace") as f:
                        files[os.path.relpath(full, root).replace(os.sep, "/")] = f.read()
            except OSError:
                pass
    return files


def by_name(files):
    lower = {p.lower(): p for p in files}
    for p in files:
        folder, name = os.path.split(p)
        clean = BACKUP.sub("", name)
        if clean != name:
            yield p, lower.get("/".join(x for x in (folder, clean) if x).lower())
            continue
        stem, ext = os.path.splitext(name)
        base = base_name(stem)
        if base and ext in CODE:
            twin = lower.get("/".join(x for x in (folder, base + ext) if x).lower())
            if twin:
                yield p, twin


def by_content(files):
    """Pairs of code files sharing at least 80% of their meaningful lines."""
    lines, where = {}, collections.defaultdict(list)
    for p, text in files.items():
        if os.path.splitext(p)[1] not in CODE:
            continue
        s = {re.sub(r"\s+", " ", l.strip()) for l in text.splitlines()}
        s = {l for l in s if len(l) > 8 and not re.match(r"(?:import|from|package|using|#include|//|\*|/\*|#)", l)}
        if len(s) >= 6:
            lines[p] = s
            for l in s:
                where[l].append(p)
    shared = collections.Counter()
    for owners in where.values():
        if 1 < len(owners) <= 25:
            for i, a in enumerate(owners):
                for b in owners[i + 1:]:
                    shared[(a, b)] += 1
    for (a, b), n in shared.items():
        score = n / len(lines[a] | lines[b])
        if score >= 0.8:
            yield a, b, round(score * 100)


def mentions(files, path):
    name = os.path.basename(path)
    stem = os.path.splitext(name)[0]
    if stem.lower() in {"index", "page", "main", "app", "layout", "route", "__init__", "style", "styles"}:
        return None  # loaded by convention or too common a word to search for
    rx = re.compile(r"(?<![\w-])" + re.escape(stem) + r"(?![\w-])")
    return sorted(p for p, t in files.items() if p != path and not p.endswith(".md") and rx.search(t))


def check(root):
    files = load(root)
    pairs = {}
    for copy, twin in by_name(files):
        key = tuple(sorted((copy, twin or copy)))
        pairs[key] = {"files": sorted({copy, twin or copy}), "why": ["name looks like another version"]}
    for a, b, score in by_content(files):
        item = pairs.setdefault(tuple(sorted((a, b))), {"files": sorted((a, b)), "why": []})
        item["why"].append("%d%% of the lines are the same" % score)
    out = sorted(pairs.values(), key=lambda x: (-len(x["why"]), x["files"]))
    for item in out:
        item["mentioned_in"] = {p: mentions(files, p) for p in item["files"]}
    return len(files), out


def main():
    ap = argparse.ArgumentParser(description="Find files that look like copies")
    ap.add_argument("project")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fail-on-found", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(a.project):
        print("Not a folder: " + a.project, file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    count, found = check(a.project)
    if a.json:
        print(json.dumps({"files": count, "groups": found}, indent=2))
    else:
        print("# Possible copies\n\nFiles read: %d. Possible pairs: %d.\n" % (count, len(found)))
        print("These are leads. Find out which file the app loads before deleting anything.\n")
        for item in found:
            print("- " + "; ".join(item["why"]))
            for p in item["files"]:
                m = item["mentioned_in"][p]
                note = "common name, check by hand" if m is None else (
                    "mentioned in " + ", ".join(m[:3]) + (" and %d more" % (len(m) - 3) if len(m) > 3 else "") if m
                    else "no mention found, may be unused")
                print("  - `%s`: %s" % (p, note))
    return 1 if a.fail_on_found and found else 0


if __name__ == "__main__":
    sys.exit(main())
