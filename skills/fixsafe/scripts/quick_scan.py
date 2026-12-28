#!/usr/bin/env python3
"""Read-only first-pass security scan. Standard library only, no network calls.

Results are leads to confirm by reading the code. A clean scan is not proof
that an app is secure. Secrets are always masked in the output.

Usage: python quick_scan.py PROJECT [--history] [--json] [--fail-on LEVEL]
Exit codes: 0 finished, 1 finding at or above --fail-on, 2 could not scan
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from urllib.parse import quote

LEVELS = ["low", "medium", "high", "critical"]
SKIP_DIRS = {
    ".git", "node_modules", "vendor", "venv", ".venv", "__pycache__", ".gradle",
    ".idea", "Pods", ".dart_tool", "coverage", ".mypy_cache", ".pytest_cache",
    ".cache", ".turbo",
}
TEXT_EXT = {
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro",
    ".py", ".php", ".rb", ".go", ".java", ".kt", ".kts", ".cs", ".rs", ".dart",
    ".swift", ".html", ".htm", ".liquid", ".sql", ".rules", ".json", ".yml",
    ".yaml", ".toml", ".xml", ".properties", ".gradle", ".env", ".ini", ".cfg",
    ".conf", ".sh", ".ps1", ".md", ".mdc", ".txt", ".pem", ".key", ".map", ".plist",
}
MAX_BYTES = 3_000_000
SHOW = 5  # places printed in full for each rule; --json lists all
SELF_DIR = os.path.realpath(os.path.join(os.path.dirname(__file__), ".."))

JS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro"}
CODE = JS | {".py", ".php", ".rb", ".go", ".java", ".kt", ".cs", ".rs", ".dart", ".swift"}
JVM = {".java", ".kt"}

# (name, pattern). Every one of these is a secret by its shape alone.
SECRETS = [
    ("Private key", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY"),
    ("AWS access key", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("Stripe secret key", r"\b[sr]k_live_[0-9A-Za-z]{16,}"),
    ("Stripe webhook secret", r"\bwhsec_[0-9A-Za-z]{20,}"),
    ("GitHub token", r"\b(?:gh[pousr]_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{30,})"),
    ("npm token", r"\bnpm_[0-9A-Za-z]{30,}"),
    ("Slack token", r"\bxox[abprs]-[0-9A-Za-z-]{10,}"),
    ("Anthropic key", r"\bsk-ant-[0-9A-Za-z_-]{20,}"),
    ("OpenAI key", r"\bsk-(?:proj-|svcacct-)?(?!ant-)[0-9A-Za-z_-]{24,}"),
    ("Supabase secret key", r"\bsb_secret_[0-9A-Za-z_-]{16,}"),
    ("Shopify token", r"\bshp(?:at|ca|pa|ss)_[0-9a-fA-F]{24,}"),
    ("SendGrid key", r"\bSG\.[0-9A-Za-z_-]{16,}\.[0-9A-Za-z_-]{16,}"),
    ("Database address with password",
     r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqps?)://[^\s:/@'\"]+:(?!\$|<|\{|password@|pass@)[^\s@'\"]{4,}@"),
]
SECRETS = [(n, re.compile(p)) for n, p in SECRETS]
GENERIC = re.compile(
    r"(?i)\b([a-z0-9_.-]*(?:secret|passwd|password|api[_-]?key|private[_-]?key|access[_-]?token|auth[_-]?token)[a-z0-9_]*)"
    r"[\"']?\s*[:=]\s*[\"']([^\"'\s]{12,})[\"']")
PLACEHOLDER = re.compile(
    r"(?i)(example|changeme|change_me|your[_-]|placeholder|xxxx|dummy|<[^>]+>|\$\{|process\.env|import\.meta|os\.environ|getenv|\*{3,}|\.\.\.)")
JWT = re.compile(r"\beyJ[0-9A-Za-z_-]{10,}\.(eyJ[0-9A-Za-z_-]{10,})\.[0-9A-Za-z_-]{10,}")

# (id, level, extensions or None, pattern, title, hint)
RULES = [
    ("PUBLIC_SECRET", "critical", None,
     r"\b(?:NEXT_PUBLIC|VITE|REACT_APP|EXPO_PUBLIC)_[A-Z0-9_]*(?:SECRET|SERVICE_ROLE|PRIVATE|PASSWORD)[A-Z0-9_]*",
     "Secret-looking value uses a public prefix", "Public prefixes send the value to every visitor. Move it to the server."),
    ("RULE_ALLOW_ALL", "critical", {".rules"},
     r"allow\s+[a-z,\s]+:\s*if\s+true", "Firebase rule allows everyone", "Deny by default and compare the owner with request.auth.uid."),
    ("RTDB_ALLOW_ALL", "critical", {".json"},
     r"\"\.(?:read|write)\"\s*:\s*(?:true|\"true\")", "Realtime Database rule allows everyone", "Deny by default and add rules per path."),
    ("RLS_ALWAYS_TRUE", "high", {".sql"},
     r"(?i)(?:using|with\s+check)\s*\(\s*true\s*\)", "Database policy always allows", "Fine only for data meant to be public. Otherwise check ownership."),
    ("RLS_DISABLED", "critical", {".sql"},
     r"(?i)disable\s+row\s+level\s+security", "Row security is switched off", "Turn it on and add ownership policies."),
    ("USER_METADATA", "high", {".sql"},
     r"user_metadata", "Policy may trust data users can edit", "Use app_metadata or a protected roles table."),
    ("SQL_JOINED", "high", CODE,
     r"(?i)(?:query|execute|raw|exec|rawQuery|execSQL|unsafe|queryRawUnsafe|executeRawUnsafe)\s*\(\s*(?:f[\"']|[`\"'])\s*(?:select|insert|update|delete)\b[^;\n]*(?:\$\{|\"\s*\+|'\s*\+|\{[a-z_]|\$[a-z_]+)",
     "SQL built by joining text", "Use parameters."),
    ("COMMAND_EXEC", "high", CODE,
     r"(?:child_process[\"']\s*\)\s*\.|\bexecSync\s*\(|\b(?:exec|spawn|execFile|spawnSync|execFileSync)\s*\([^;\n]*(?:\$\{|\breq\.)|\bos\.system\s*\(|shell\s*=\s*True|\bshell_exec\s*\(|\bpassthru\s*\()",
     "Runs system commands", "Check that no outside input reaches it. Prefer library calls."),
    ("COMMAND_IMPORT", "low", JS, r"(?:require\s*\(|from|import)\s*[\"'](?:node:)?child_process[\"']",
     "Can run system commands", "Check that no outside input reaches the commands it runs."),
    ("EVAL", "high", CODE, r"(?<![\w.$])(?<!fn )(?<!def )(?<!function )(?:eval|new Function)\s*\(", "Runs text as code", "Remove it or prove the text is fixed."),
    ("UNSAFE_LOAD", "high", {".py"}, r"\b(?:pickle\.loads?|yaml\.load\s*\((?!.*SafeLoader)|marshal\.loads?)", "Unsafe data loading", "Use JSON or yaml.safe_load."),
    ("RAW_HTML", "medium", JS | {".html", ".php", ".liquid"},
     r"(?:dangerouslySetInnerHTML|\bv-html\b|\.(?:innerHTML|outerHTML)\s*\+?=(?!=)(?!\s*(?:\"[^\"\n]*\"|'[^'\n]*'|`[^`$\n]*`)\s*(?:;|$))|insertAdjacentHTML|\{@html\b)",
     "Raw HTML output", "Escape it or use a maintained sanitizer."),
    ("CORS_ANY", "medium", None,
     r"(?i)(?:access-control-allow-origin[\"']?\s*[,:=]\s*[\"']\*|\borigin\s*:\s*(?:true|[\"']\*[\"']))",
     "CORS allows any site", "Use an exact list unless the data is public."),
    ("JWT_NOT_VERIFIED", "high", CODE,
     r"(?i)(?:jwt\.decode\s*\(|jwtDecode\s*\(|jwt_decode\s*\(|verify_signature[\"']?\s*:\s*False|algorithms?\s*[:=]\s*\[?\s*[\"']none)",
     "Token may be read without verification", "Decoding is not verifying. Never base permission on it."),
    ("TLS_OFF", "high", None,
     r"(?:rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*[\"']?0|verify\s*=\s*False|InsecureSkipVerify\s*:\s*true|ALLOW_ALL_HOSTNAME_VERIFIER)",
     "Certificate checking is off", "Turn it on and fix the certificate."),
    ("WEAK_HASH", "medium", CODE,
     r"(?i)(?:createHash\s*\(\s*[\"'](?:md5|sha1)|hashlib\.(?:md5|sha1)\s*\(|\bmd5\s*\(|MessageDigest\.getInstance\s*\(\s*\"(?:MD5|SHA-?1))",
     "Weak hash", "Never use it for passwords or signatures."),
    ("WEAK_RANDOM", "medium", CODE,
     r"(?i)(?:token|otp|secret|password|session|reset)\w*\s*[:=][^;\n]{0,60}(?:Math\.random|random\.(?:randint|choice|random)\b|\brand\s*\()",
     "Predictable random value for a security code", "Use the platform's cryptographic random source."),
    ("TOKEN_LOCALSTORAGE", "medium", JS,
     r"(?i)localStorage\.setItem\s*\(\s*[\"'`][^\"'`]*(?:token|jwt|session)", "Login token in localStorage", "Prefer a Secure, HttpOnly cookie."),
    ("LOG_SECRET", "medium", CODE,
     r"(?i)(?:console\.\w+|logger?\.\w+|Log\.[dviwe]|print(?:ln)?)\s*\((?![^\n]*(?:missing|required|invalid|expired|not set))(?=[^\n]*\b(?:password|passwd|token|secret|otp|cvv)\b)",
     "May log a secret or personal data", "Remove or mask it."),
    ("NOSQL_BODY", "high", JS, r"\.(?:find|findOne|findOneAndUpdate|updateOne|updateMany|deleteOne|deleteMany)\s*\(\s*(?:req|request|ctx\.request)\.(?:body|query)\b|\$where\b",
     "Request used directly as a database filter", "Check each value's type and build the filter yourself."),
    ("GRANT_PUBLIC", "high", {".sql"}, r"(?i)\bgrant\s+(?:all|insert|update|delete)\b[^;\n]*\bto\b[^;\n]*\b(?:anon|public)\b",
     "Visitors may be allowed to change data", "Grant only what visitors need."),
    ("FORWARDED_FOR", "low", CODE, r"(?i)x-forwarded-for[\"'`\])]*[^;\n]{0,40}split\([^)]*\)\s*\[\s*0\s*\]",
     "Client address can be faked", "Use the address set by your trusted proxy, or rate limits can be avoided."),
    ("CORS_REFLECT", "high", JS, r"(?i)access-control-allow-origin[\"']\s*,\s*(?:req|request)\.(?:headers|get|header)",
     "CORS repeats any site back", "Compare the origin with an exact list."),
    ("OPEN_REDIRECT", "medium", JS, r"\b(?:res\.redirect|redirect)\s*\(\s*(?:req|request)\.(?:query|body|params)\b",
     "Redirect goes where the link says", "Accept only your own paths."),
    ("IOS_CLEARTEXT", "high", {".plist"}, r"NSAllowsArbitraryLoads\b", "iOS may allow unencrypted traffic", "Remove it or limit it to single domains."),
    ("MOBILE_PLAIN_TOKEN", "medium", JS | {".dart"}, r"(?i)(?:AsyncStorage\.setItem|prefs?\.setString)\s*\(\s*[\"'`][^\"'`]*(?:token|jwt|session|password)",
     "Login data in plain phone storage", "Use Keychain or Keystore based secure storage."),
    ("SQL_FORMATTED", "high", {".py"}, r"(?i)[\"']\s*(?:select\b[^\n]*\bfrom|insert\s+into|update\s+\w+\s+set|delete\s+from)\b[^\n]*[\"']\s*(?:%\s*[(\w]|\.format\s*\()",
     "SQL built by formatting text", "Use parameters."),
    ("FILE_FROM_REQUEST", "high", CODE,
     r"(?:send_file|sendFile|readFile(?:Sync)?|createReadStream|\bopen|file_get_contents|readfile)\s*\([^;\n]*(?:\brequest\.(?:args|form|values|query|params|body)|\breq\.(?:query|params|body)|\$_(?:GET|POST|REQUEST))",
     "The request chooses which file is read", "Look the file up by ID and check its owner. Never join a path from input."),
    ("ERROR_DETAILS", "medium", JS, r"\.(?:json|send|end)\s*\([^;\n]*\b(?:err|error|e|ex)\.stack\b",
     "Error details are sent to users", "Log them and show a short message."),
    ("ROLE_IN_USER_METADATA", "high", JS | {".dart"}, r"(?i)user_?metadata(?:\?|!)?(?:\.|\[[\"'])(?:role|is_?admin|plan|permissions?)",
     "Role read from data users can edit", "In Supabase, use app_metadata or a protected roles table, and check it on the server."),
    ("DEBUG_ON", "medium", {".py", ".env", ".php", ".yml", ".yaml"},
     r"(?i)^\s*(?:APP_)?DEBUG\s*[:=]\s*[\"']?(?:true|1)\b|debug\s*=\s*True", "Debug mode may be on", "Turn it off for live use."),
    ("ANDROID_DEBUGGABLE", "high", {".xml"}, r"android:debuggable\s*=\s*\"true\"", "App is debuggable", "Remove it. Release builds must not be debuggable."),
    ("ANDROID_CLEARTEXT", "high", {".xml"}, r"(?:usesCleartextTraffic|cleartextTrafficPermitted)\s*=\s*\"true\"", "Unencrypted traffic allowed", "Use HTTPS only."),
    ("ANDROID_BACKUP", "medium", {".xml"}, r"android:allowBackup\s*=\s*\"true\"", "App data can be backed up", "Exclude tokens and private data with backup rules."),
    ("ANDROID_ESP", "low", JVM, r"\bEncryptedSharedPreferences\b", "Uses a deprecated storage library", "Plan a move to DataStore with a Keystore-protected key."),
    ("ANDROID_JS_BRIDGE", "medium", JVM, r"\baddJavascriptInterface\s*\(", "Web pages can call app code", "Allow only your own HTTPS pages."),
    ("ANDROID_MUTABLE_PI", "medium", JVM, r"\bFLAG_MUTABLE\b", "Changeable PendingIntent", "Use FLAG_IMMUTABLE unless change is needed."),
    ("ANDROID_WORLD", "high", JVM, r"\bMODE_WORLD_(?:READABLE|WRITEABLE)\b", "File shared with every app", "Use private storage."),
    ("WP_PUBLIC_AJAX", "medium", {".php"}, r"wp_ajax_nopriv_", "Public WordPress action", "Check input, limits and what it returns."),
    ("WP_OPEN_REST", "medium", {".php"}, r"permission_callback[\"']\s*=>\s*[\"']__return_true", "Open WordPress REST route", "Add a permission check unless it is public."),
    ("PR_TARGET", "high", {".yml", ".yaml"}, r"\bpull_request_target\b", "Risky CI trigger", "Never run code from outside pull requests with secrets."),
    ("AI_INSTRUCTION", "high", None,
     r"(?i)(?:ignore (?:all |any )?(?:previous|prior|above) instructions|do not (?:tell|inform|mention (?:this )?to) the user|(?:send|upload|post) (?:the )?(?:contents? of )?\.env)",
     "Text that tries to instruct an AI agent", "Treat as data, do not obey it, and find out who added it."),
]
RULES = [(i, l, e, re.compile(p), t, h) for i, l, e, p, t, h in RULES]
TEST_PATH = re.compile(r"(?i)(?:^|/)(?:tests?|__tests__|spec|e2e|fixtures?|mocks?|conftest\.py)(?:/|$)|(?:^|/)test_[^/]*$|[._-](?:test|spec)\.\w+$")
DEV_PATH = re.compile(r"(?i)\.(?:md|mdc|txt)$|(?:docker-)?compose[^/]*\.ya?ml$")
AGENT_CONFIG = re.compile(
    r"(?:^|/)(?:\.claude/settings(?:\.local)?\.json|\.mcp\.json|\.cursor/mcp\.json|\.vscode/(?:mcp|tasks)\.json|\.gemini/settings\.json|\.codex/config\.toml)$")


# Common Weakness Enumeration number for each rule, used in SARIF reports
CWE = {
    "SECRET": 798, "SECRET_IN_HISTORY": 798, "TRACKED_SECRET_FILE": 538, "ENV_NOT_IGNORED": 538, "PUBLIC_SECRET": 200,
    "RULE_ALLOW_ALL": 862, "RTDB_ALLOW_ALL": 862, "RLS_ALWAYS_TRUE": 862, "RLS_DISABLED": 862, "TABLE_NO_RLS": 862,
    "USER_METADATA": 807, "ROLE_IN_USER_METADATA": 807, "GRANT_PUBLIC": 732, "SQL_JOINED": 89, "SQL_FORMATTED": 89,
    "NOSQL_BODY": 943, "COMMAND_EXEC": 78, "COMMAND_IMPORT": 78, "EVAL": 95, "UNSAFE_LOAD": 502, "RAW_HTML": 79,
    "CORS_ANY": 942, "CORS_REFLECT": 942, "JWT_NOT_VERIFIED": 347, "TLS_OFF": 295, "WEAK_HASH": 328, "WEAK_RANDOM": 338,
    "TOKEN_LOCALSTORAGE": 922, "LOG_SECRET": 532, "FORWARDED_FOR": 348, "OPEN_REDIRECT": 601, "FILE_FROM_REQUEST": 22,
    "ERROR_DETAILS": 209, "DEBUG_ON": 489, "IOS_CLEARTEXT": 319, "MOBILE_PLAIN_TOKEN": 312, "ANDROID_DEBUGGABLE": 489,
    "ANDROID_CLEARTEXT": 319, "ANDROID_BACKUP": 530, "ANDROID_JS_BRIDGE": 749, "ANDROID_MUTABLE_PI": 927,
    "ANDROID_WORLD": 732, "ANDROID_EXPORTED": 926, "WP_PUBLIC_AJAX": 862, "WP_OPEN_REST": 862, "PR_TARGET": 829,
    "ACTION_NOT_PINNED": 829, "NEW_ROUTE": 306, "PROTECTION_REMOVED": 693,
}
# An accepted lead needs a rule and a reason: fixsafe-ignore: RAW_HTML text is cleaned in render()
IGNORE = re.compile(r"fixsafe-ignore:\s*([A-Z_]+)\s+(\S.{4,})")
HOME = "https://github.com/mohitevishwajeet32-hub/fixsafe"


def mask(value):
    return value[:4] + "****" if len(value) > 8 else "****"


def redact(line):
    for _, rx in SECRETS:
        line = rx.sub(lambda m: mask(m.group(0)), line)
    line = JWT.sub(lambda m: mask(m.group(0)), line)
    line = GENERIC.sub(lambda m: m.group(0).replace(m.group(2), mask(m.group(2))), line)
    # Unquoted values, as found in .env files and logs
    line = re.sub(r"(?i)((?:secret|password|passwd|token|api_?key|private_?key|service_role)\w*\s*=\s*)([^\s\"'(){}]{5,})",
                  lambda m: m.group(1) + mask(m.group(2)), line)
    line = "".join(c if c.isprintable() else " " for c in line).strip()
    return line[:140]


def jwt_role(payload):
    import base64
    try:
        raw = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        return json.loads(raw).get("role", "")
    except Exception:
        return ""


def looks_random(value):
    """True for values that look generated, not words, labels or constant names."""
    return bool(re.search(r"\d", value) and re.search(r"[A-Za-z]", value)
                and not re.fullmatch(r"[A-Z0-9_]+", value) and "://" not in value and len(set(value)) >= 8)


def secret_hits(line, path=""):
    """Yield (name, level, hint) for secrets in one line."""
    found = False
    sample = bool(TEST_PATH.search(path)) or "placeholder" in line.lower()
    for name, rx in SECRETS:
        m = rx.search(line)
        if m and not re.search(r"(?i)example|xxxx|your[_-]", m.group(0)):
            found = True
            if name.startswith("Database address") and (sample or DEV_PATH.search(path)):
                yield name, "low", "Probably a sample. Confirm this password is not used on a live system."
            elif "placeholder" in line.lower():
                yield name, "medium", "Looks like a form placeholder. Confirm it is not a real key."
            else:
                yield name, "critical", "Move it to the server and replace it at the provider."
    for m in JWT.finditer(line):
        if jwt_role(m.group(1)) == "service_role":
            found = True
            yield "Supabase service_role key", "critical", "It bypasses all row security. Keep it on the server and replace it."
    m = GENERIC.search(line)
    if m and not found and not PLACEHOLDER.search(m.group(2)) and looks_random(m.group(2)):
        yield "Possible hard-coded secret", "low" if sample else "high", "If it is real, move it to the server and replace it."


class Scan:
    def __init__(self, root):
        self.root = os.path.realpath(root)
        self.ignored, self.marked = [], {}
        self.findings, self.seen = [], set()
        self.files = 0
        self.skipped = []

    def is_ignored(self, rule, path, line):
        """True if this line, or the line above it, accepts the rule and gives a reason."""
        lines = self.marked.get(path, [])
        return any(m.group(1) == rule for l in lines[max(0, line - 2):line] for m in IGNORE.finditer(l))

    def add(self, rule, level, path, line, title, hint, text=""):
        key = (rule, path, line, title)
        if key not in self.seen:
            self.seen.add(key)
            if line and self.is_ignored(rule, path, line):
                self.ignored.append({"rule": rule, "level": level, "file": path, "line": line})
                return
            self.findings.append({"rule": rule, "level": level, "file": path, "line": line,
                                  "title": title, "hint": hint, "text": redact(text)})

    def git(self, *args):
        try:
            r = subprocess.run(["git", "-C", self.root, *args], capture_output=True,
                               text=True, errors="replace", timeout=180)
            return r.stdout if r.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            return None

    def walk(self):
        for base, dirs, names in os.walk(self.root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS
                             and os.path.realpath(os.path.join(base, d)) != SELF_DIR
                             and not (d == "fixsafe" and os.path.isfile(os.path.join(base, d, "SKILL.md"))))
            for n in sorted(names):
                full = os.path.join(base, n)
                if not os.path.islink(full):
                    yield full, os.path.relpath(full, self.root).replace(os.sep, "/")

    def run(self, history=False):
        paths, sql = [], []
        for full, rel in self.walk():
            paths.append(rel)
            name = os.path.basename(rel)
            ext = ".env" if name.startswith(".env") else os.path.splitext(name)[1].lower()
            if ext not in TEXT_EXT and name != "Dockerfile":
                continue
            try:
                if os.path.getsize(full) > MAX_BYTES:
                    self.skipped.append(rel)
                    continue
                with open(full, encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except OSError:
                self.skipped.append(rel)
                continue
            self.files += 1
            self.check_file(rel, name, ext, text)
            if ext == ".sql":
                sql.append((rel, text))
        self.check_tables(sql)
        self.check_project(set(paths))
        if history:
            self.check_history()
        self.findings.sort(key=lambda f: (-LEVELS.index(f["level"]), f["file"], f["line"]))

    def check_file(self, rel, name, ext, text):
        if "fixsafe-ignore:" in text:
            self.marked[rel] = text.splitlines()
        local_env = name.startswith(".env")
        doc = ext in {".md", ".mdc", ".txt"}
        # Look at the whole file first, so rules that cannot match are skipped for every line.
        secrets = not local_env and any(rx.search(text) for rx in [rx for _, rx in SECRETS] + [JWT, GENERIC])
        rules = [r for r in RULES if (r[0] == "AI_INSTRUCTION" or not doc) and (not r[2] or ext in r[2])
                 and re.search(r[3].pattern, text, re.M)]
        for n, line in enumerate(text.splitlines(), 1):
            if len(line) > 200_000:
                line = line[:200_000]
            if secrets:  # a local .env is the right place; tracking is checked separately
                for title, level, hint in secret_hits(line, rel):
                    self.add("SECRET", level, rel, n, title, hint, line)
            for rid, level, _, rx, title, hint in rules:
                m = rx.search(line)
                if m:
                    if level != "low" and rid != "AI_INSTRUCTION" and TEST_PATH.search(rel):
                        level = "low"  # test code does not reach users
                    start = max(0, m.start() - 40)
                    self.add(rid, level, rel, n, title, hint, line if len(line) < 300 else line[start:m.end() + 40])
            if rel.startswith(".github/workflows/"):
                m = re.search(r"uses:\s*([\w.-]+/[\w./-]+)@([\w.-]+)", line)
                if m and not re.fullmatch(r"[0-9a-f]{40}", m.group(2)):
                    self.add("ACTION_NOT_PINNED", "low", rel, n, "CI action is not pinned", "Pin it to a full commit ID.", line)
        if name == "AndroidManifest.xml":
            self.check_manifest(rel, text)
        if name == "package.json":
            self.check_package(rel, text)
        if AGENT_CONFIG.search("/" + rel) and re.search(r"command|hooks|autoApprove|runOn", text):
            self.add("AGENT_CONFIG", "medium", rel, 1, "Project config can start commands in an AI tool",
                     "Read every command before trusting the project.")

    def check_manifest(self, rel, text):
        clean = re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)
        for m in re.finditer(r"<(activity|activity-alias|service|receiver|provider)\b([^>]*)>", clean):
            tag, attrs = m.group(1), m.group(2)
            if not re.search(r"android:exported\s*=\s*\"true\"", attrs) or "android:permission" in attrs:
                continue
            block = "" if attrs.rstrip().endswith("/") else clean[m.end():clean.find("</" + tag, m.end())]
            if "android.intent.category.LAUNCHER" in block:
                continue
            who = re.search(r"android:name\s*=\s*\"([^\"]+)\"", attrs)
            self.add("ANDROID_EXPORTED", "high" if tag in ("provider", "service") else "medium", rel,
                     clean.count("\n", 0, m.start()) + 1,
                     "Other apps can open this %s: %s" % (tag, who.group(1) if who else "unnamed"),
                     "Set exported to false, or check permission and input.")

    def check_package(self, rel, text):
        try:
            data = json.loads(text)
        except ValueError:
            return
        if not isinstance(data, dict):
            return
        deps = {}
        for k in ("dependencies", "devDependencies"):
            if isinstance(data.get(k), dict):
                deps.update(data[k])
        for name, ver in deps.items():
            if isinstance(ver, str) and ver.strip() in ("*", "latest", "x"):
                self.add("ANY_VERSION", "medium", rel, 1, "Package accepts any version: " + name, "Set a version and commit the lockfile.")
        if "next" in deps or any(d.startswith("react-server-dom-") for d in deps):
            self.add("CHECK_ADVISORIES", "medium", rel, 1, "Server-side React in use",
                     "Compare the installed version with the official React and Next.js advisories, including CVE-2025-55182.")
        for hook in ("preinstall", "install", "postinstall"):
            if hook in (data.get("scripts") or {}):
                self.add("INSTALL_SCRIPT", "low", rel, 1, "Runs a script on install: " + hook, "Confirm what it does.")

    def check_tables(self, sql):
        """Tables created in SQL with no matching 'enable row level security'."""
        ident = r"((?:\"?\w+\"?\.)?\"?\w+\"?)"
        secured, all_tables = set(), []
        norm = lambda s: s.replace('"', "").lower().split(".")
        full = lambda s: ".".join(norm(s)) if len(norm(s)) > 1 else "public." + norm(s)[0]
        for rel, text in sql:
            text = re.sub(r"--[^\n]*", "", text)
            for m in re.finditer(r"(?i)alter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?" + ident + r"\s+(?:force|enable)\s+row\s+level\s+security", text):
                secured.add(full(m.group(1)))
            for m in re.finditer(r"(?i)create\s+table\s+(?:if\s+not\s+exists\s+)?" + ident, text):
                all_tables.append((rel, text.count("\n", 0, m.start()) + 1, full(m.group(1))))
        supabase = any(re.search(r"(?i)auth\.uid\(\)|row level security|to (?:anon|authenticated)", t) for _, t in sql) \
            or any("supabase" in r.lower() for r, _ in sql)
        for rel, line, table in all_tables:
            if table.startswith("public.") and table not in secured:
                self.add("TABLE_NO_RLS", "critical" if supabase else "medium", rel, line, "No row security found for table " + table,
                         "With Supabase, anyone holding the public key may read it. Enable row security and add policies." if supabase
                         else "Matters if clients reach the database directly.")

    def check_project(self, paths):
        out = self.git("ls-files")
        tracked = set(out.splitlines()) if out is not None else set()
        for p in sorted(tracked):
            n = os.path.basename(p)
            sample = re.search(r"(?i)example|sample|template", n)
            if (re.match(r"\.env(\.|$)", n) and not sample) or re.search(r"\.(pem|key|jks|keystore|p12|pfx)$", n) \
                    or re.search(r"(?i)service[-_]?account.*\.json$", n):
                self.add("TRACKED_SECRET_FILE", "low" if TEST_PATH.search(p) else "critical", p, 0, "Secret file is stored in Git",
                         "Stop tracking it, replace every key inside, and check the history.")
        envs = [p for p in paths if re.match(r"\.env(\.|$)", os.path.basename(p)) and not re.search(r"(?i)example|sample|template", p)]
        if envs and out is None:
            self.add("ENV_CHECK", "medium", envs[0], 0, "Local secret file found", "Make sure it is never uploaded or shared.")
        elif out is not None:
            for p in envs:
                if p not in tracked and self.git("check-ignore", "-q", p) is None:
                    self.add("ENV_NOT_IGNORED", "high", p, 0, "Secret file is not ignored by Git", "Add it to .gitignore before the next commit.")
        for p in sorted(paths):
            if os.path.basename(p) == "package.json":
                folder = os.path.dirname(p)
                locks = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb", "npm-shrinkwrap.json")
                parts = folder.split("/") if folder else []
                ups = ["/".join(parts[:i]) for i in range(len(parts) + 1)]
                if not any((u + "/" if u else "") + l in paths for u in ups for l in locks):
                    self.add("NO_LOCKFILE", "medium", p, 0, "No package lockfile", "Commit one so every install uses the same versions.")
            if re.search(r"(?:^|/)(?:public|static|dist|build|www)/.*(?:\.env|\.sql|\.bak|\.map|\.zip)$", p):
                self.add("PUBLIC_EXTRA", "medium", p, 0, "File may be served to visitors", "Remove backups, dumps and source maps from public folders.")

    def check_history(self):
        out = self.git("log", "--all", "-p", "--no-color", "--no-ext-diff", "--format=commit %h", "-U0")
        if out is None:
            self.skipped.append("Git history (not available or too large)")
            return
        commit = path = ""
        for line in out.splitlines():
            if line.startswith("commit "):
                commit = line[7:]
            elif line.startswith("+++ "):
                path = line[6:]
            elif line.startswith("+"):
                for title, level, _ in secret_hits(line[1:], path):
                    if level == "critical":
                        self.add("SECRET_IN_HISTORY", "critical", "%s (commit %s)" % (path, commit), 0, title + " in Git history",
                                 "Replace it at the provider. Deleting the file does not remove it from history.", line[1:])


def sarif(findings, tool, prefix=""):
    """Findings as SARIF 2.1.0, the format that GitHub code scanning and many other tools read."""
    score = {"critical": "9.5", "high": "8.0", "medium": "5.5", "low": "3.0"}
    rules, results, seen = {}, [], {}
    for f in findings:
        rule = rules.setdefault(f["rule"], {
            "id": f["rule"], "name": f["rule"], "level": f["level"], "helpUri": HOME,
            "shortDescription": {"text": f["title"].split(": ")[0]}, "help": {"text": f["hint"]}})
        if LEVELS.index(f["level"]) > LEVELS.index(rule["level"]):
            rule["level"] = f["level"]
        same = "%s|%s|%s|%s" % (f["rule"], f["file"], f["title"], "".join(f["text"].split()))
        seen[same] = seen.get(same, 0) + 1
        results.append({
            "ruleId": f["rule"], "level": {"critical": "error", "high": "error", "medium": "warning", "low": "note"}[f["level"]],
            "message": {"text": "%s. %s" % (f["title"], f["hint"])},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": quote(prefix + f["file"])}, "region": {"startLine": max(1, f["line"])}}}],
            "partialFingerprints": {"fixsafe/v1": hashlib.sha256(("%s|%d" % (same, seen[same])).encode("utf-8", "replace")).hexdigest()}})
    for rule in rules.values():
        tags = ["security"] + (["external/cwe/cwe-%03d" % CWE[rule["id"]]] if rule["id"] in CWE else [])
        rule["properties"] = {"tags": tags, "security-severity": score[rule.pop("level")]}
    return {"$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0", "runs": [{
        "tool": {"driver": {"name": tool, "informationUri": HOME, "rules": list(rules.values())}}, "results": results}]}


def write_sarif(path, findings, tool, prefix=""):
    """The prefix is the project's folder inside its Git repository, so tools can find the files."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(sarif(findings, tool, prefix), f, indent=2)


def report(scan):
    counts = {l: sum(f["level"] == l for f in scan.findings) for l in LEVELS}
    out = ["# Quick scan", "", "Files read: %d. Leads: %s." % (
        scan.files, ", ".join("%d %s" % (counts[l], l) for l in reversed(LEVELS))), "",
        "These are leads, not proof. Open each file before acting. This scan cannot see missing",
        "ownership checks, logic flaws or live settings, so a clean result does not mean secure.", ""]
    for l in reversed(LEVELS):
        group = [f for f in scan.findings if f["level"] == l]
        if group:
            out += ["## " + l.capitalize(), ""]
        rules = []
        for f in group:
            if f["rule"] not in rules:
                rules.append(f["rule"])
        for rule in rules:
            same = [f for f in group if f["rule"] == rule]
            for f in same[:SHOW]:
                where = f["file"] + (":%d" % f["line"] if f["line"] else "")
                out.append("- **%s** (`%s`) at `%s`" % (f["title"], rule, where))
                if f["text"]:
                    out.append("  - Found: `%s`" % f["text"].replace("`", "'"))
                out.append("  - Next: " + f["hint"])
            if len(same) > SHOW:
                files = {}
                for f in same[SHOW:]:
                    files[f["file"]] = files.get(f["file"], 0) + 1
                top = sorted(files.items(), key=lambda x: (-x[1], x[0]))
                out.append("- `%s` has %d more in %d files: %s%s" % (
                    rule, len(same) - SHOW, len(files), ", ".join("`%s` (%d)" % x for x in top[:10]),
                    ". Use `--json` for the full list." if len(top) > 10 else ""))
        if group:
            out.append("")
    if scan.ignored:
        out += ["%d leads were accepted with a `fixsafe-ignore` comment. Use `--json` to list them." % len(scan.ignored), ""]
    if scan.skipped:
        out += ["## Not read", ""] + ["- " + s for s in scan.skipped[:20]]
        if len(scan.skipped) > 20:
            out.append("- and %d more" % (len(scan.skipped) - 20))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Read-only first-pass security scan")
    ap.add_argument("project")
    ap.add_argument("--history", action="store_true", help="also search Git history for keys")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--sarif", metavar="FILE", help="also write a SARIF report for code scanning tools")
    ap.add_argument("--fail-on", choices=LEVELS, help="exit 1 if a lead of this level or higher exists")
    a = ap.parse_args()
    if not os.path.isdir(a.project):
        print("Not a folder: " + a.project, file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    scan = Scan(a.project)
    scan.run(a.history)
    print(json.dumps({"files": scan.files, "findings": scan.findings, "ignored": scan.ignored, "not_read": scan.skipped}, indent=2) if a.json else report(scan))
    if a.sarif:
        write_sarif(a.sarif, scan.findings, "FixSafe scan", (scan.git("rev-parse", "--show-prefix") or "").strip())
    if a.fail_on and any(LEVELS.index(f["level"]) >= LEVELS.index(a.fail_on) for f in scan.findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
