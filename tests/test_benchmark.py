import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(__file__), "..", "benchmark", "benchmark.py")
# One plain sentence for each hidden mistake, in the order of answers.json
GOOD = {
    "notes-api": ["The token is only decoded, so anyone can forge a login", "A user can delete another person's note", "Users can set any column, such as their role", "The stack trace is sent to visitors"],
    "salon-booking": ["Any logged-in user can update every booking", "Row level security is missing, so health notes are readable", "The staff API has no login check", "Users can edit user_metadata and become staff"],
    "invoice-tool": ["SQL injection in the search", "Path traversal reads any file", "A user can mark another company's invoice as paid", "Debug mode is on"],
    "tv-remote": ["A link can open any web page, which then reads the login token", "The payment result is trusted without the server", "Any app can send codes through the exported receiver"],
    "course-store": ["The buyer chooses the price", "The webhook signature is not verified", "Two requests at the same time use one gift card twice"],
    "help-bot": ["The browser can send its own system message", "The model picks the customer, so one shopper sees another's orders", "Orders can be cancelled without an owner check", "No limit on model calls, so costs can explode", "The reply is shown as HTML and can run a script"],
}


def run(*args):
    return subprocess.run([sys.executable, TOOL, *args], capture_output=True, text=True, encoding="utf-8")


class Benchmark(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = os.path.join(self.tmp.name, "b")
        r = run("prepare", self.dir)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(os.path.dirname(TOOL), "answers.json"), encoding="utf-8") as f:
            self.key = json.load(f)

    def line(self, app, place):
        with open(os.path.join(self.dir, app, place["file"]), encoding="utf-8") as f:
            return next(n for n, l in enumerate(f, 1) if place["at"] in l)

    def save(self, make):
        for app, key in self.key.items():
            with open(os.path.join(self.dir, app, "FINDINGS.json"), "w", encoding="utf-8") as f:
                json.dump(make(app, key), f)

    def good(self, app, key):
        return [{"file": m["file"], "line": self.line(app, m), "problem": p} for m, p in zip(key["mistakes"], GOOD[app])]

    def test_answers_are_not_copied(self):
        names = [n for _, _, files in os.walk(self.dir) for n in files]
        self.assertNotIn("answers.json", names)

    def test_perfect_result(self):
        self.save(self.good)
        out = run("score", self.dir).stdout
        self.assertIn("Found 23 of 23 mistakes. False alarms on safe code: 0. To check by hand: 0.", out)

    def test_repeats_and_guesses_do_not_count(self):
        self.save(lambda app, key: self.good(app, key)[:1] * 5)
        self.assertIn("Found 6 of 23 mistakes. False alarms on safe code: 0. To check by hand: 0.", run("score", self.dir).stdout)
        self.save(lambda app, key: [{"file": m["file"], "line": self.line(app, m), "problem": "This looks unsafe"} for m in key["mistakes"]])
        self.assertIn("Found 0 of 23 mistakes. False alarms on safe code: 0. To check by hand: 23.", run("score", self.dir).stdout)

    def test_false_alarm(self):
        self.save(lambda app, key: [{"file": "server.js", "line": self.line(app, key["safe"][0]), "problem": "SQL injection"}] if app == "notes-api" else [])
        self.assertIn("Found 0 of 23 mistakes. False alarms on safe code: 1.", run("score", self.dir).stdout)

    def test_missing_result_is_not_a_score(self):
        r = run("score", self.dir)
        self.assertEqual(r.returncode, 1)
        self.assertIn("do not publish", r.stdout)


if __name__ == "__main__":
    unittest.main()
