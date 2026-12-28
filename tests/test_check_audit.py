import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..", "skills", "fixsafe")
with open(os.path.join(ROOT, "references", "checklist.md"), encoding="utf-8") as f:
    IDS = re.findall(r"^- \*\*([A-Z]{3}-\d+)\*\*", f.read(), re.M)


def check(text):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "AUDIT.md")
        for name in ("app.js", "api.js"):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write("x\n" * 9)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "check_audit.py"), path],
                              capture_output=True, text=True, encoding="utf-8")


def table(**changes):
    rows = {i: "PASS | `app.js:1`" for i in IDS}
    rows.update({k.replace("_", "-"): v for k, v in changes.items()})
    return "\n".join("| %s | %s |" % (i, r) for i, r in rows.items() if r)


class CheckAudit(unittest.TestCase):
    def test_ids_are_unique(self):
        self.assertEqual(len(IDS), len(set(IDS)))

    def test_complete_report(self):
        r = check(table(KEY_2="CAN'T VERIFY | no Git access", PAY_1="N/A | no payments", LOG_1="FAIL | High | `api.js:9`"))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Checks: %d of %d" % (len(IDS), len(IDS)), r.stdout)

    def test_problems_are_reported(self):
        for change, words in (({"MOB_3": None}, "No result for: MOB-3"), ({"LOG_1": "FAIL | `api.js:9`"}, "no severity"),
                              ({"LOG_1": "PASS | looks fine"}, "no evidence"),
                              ({"LOG_1": "N/A |"}, "no reason"), ({"LOG_1": "PASS | `app.js:10`"}, "no line 10"),
                              ({"LOG_1": "PASS | `gone.js:1`"}, "File not found: gone.js")):
            r = check(table(**change))
            self.assertEqual(r.returncode, 1)
            self.assertIn(words, r.stdout)

    def test_totals_must_match(self):
        good = "%d passed, 0 failed\n" % len(IDS)
        self.assertEqual(check(good + table()).returncode, 0)
        self.assertIn("The report says 3 failed", check("3 failed\n" + table()).stdout)
        head = "| Critical | High | Medium | Low |\n| --- | --- | --- | --- |\n| 1 | 0 | 0 | 0 |\n\n"
        self.assertIn("1 Critical findings, but lists 0", check(head + table()).stdout)
        self.assertEqual(check(head + "- **Severity:** Critical, because\n\n" + table()).returncode, 0)

    def test_sample_report(self):
        sample = os.path.join(ROOT, "..", "..", "examples", "weak-shop", "AUDIT.md")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "check_audit.py"), sample],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_full_secret_is_refused_and_not_repeated(self):
        key = "sk_" + "live_" + "a1B2c3D4e5F6g7H8i9J0k1L2"
        r = check(table() + "\nKey: " + key)
        self.assertEqual(r.returncode, 1)
        self.assertIn("full secret", r.stdout)
        self.assertNotIn(key, r.stdout)


if __name__ == "__main__":
    unittest.main()
