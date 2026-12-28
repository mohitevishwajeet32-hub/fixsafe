import json
import os
import subprocess
import sys
import tempfile
import unittest

GUARD = os.path.join(os.path.dirname(__file__), "..", "skills", "fixsafe", "scripts", "guard.py")
ROUTES = """const app = require("./app");
app.get("/orders", requireUser, (req, res) => {
  res.json(orders.filter(o => o.userId === req.user.id));
});
eval(oldProblem);
"""
TEST = "// fixsafe: ACC-1 customers see only their own orders\ntest('other order', check);\n"


class Project:
    """A small Git project with one commit."""
    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.git("init", "-q")
        self.write({"src/routes.js": ROUTES, "src/login.js": "login();\n", "tests/orders.test.js": TEST, "readme.md": "x\n",
                    "security-tests.json": json.dumps({"tests": [{"name": "one"}, {"name": "two"}]})})
        self.commit()
        return self

    def __exit__(self, *_):
        self.tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", "-C", self.dir, "-c", "user.name=t", "-c", "user.email=t@example.com", *args], check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def write(self, files):
        for path, text in files.items():
            full = os.path.join(self.dir, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(text)

    def run(self, *args, folder=""):
        return subprocess.run([sys.executable, GUARD, os.path.join(self.dir, folder), *args], capture_output=True, text=True, encoding="utf-8")

    def leads(self, *args, folder=""):
        r = self.run("--json", *args, folder=folder)
        assert r.returncode == 0, r.stderr
        return [(f["rule"], f["file"], f["line"]) for f in json.loads(r.stdout)["leads"]]


class Guard(unittest.TestCase):
    def test_no_change_and_old_problems_are_quiet(self):
        with Project() as p:
            self.assertEqual(p.leads(), [])
            p.write({"src/routes.js": ROUTES + "const total = 1;\n"})
            self.assertEqual(p.leads(), [])

    def test_new_risky_line(self):
        with Project() as p:
            p.write({"src/routes.js": ROUTES + "eval(again);\n"})
            self.assertEqual(p.leads(), [("EVAL", "src/routes.js", 6)])

    def test_new_routes(self):
        safe = ['app.post("/a", requireUser, save);\n', 'app.post("/login", save);\n',
                'app.post("/hook", (req, res) => {\n  if (!validSignature(req)) return;\n});\n']
        for code in safe:
            with Project() as p:
                p.write({"src/routes.js": ROUTES + code})
                self.assertEqual(p.leads(), [], code)
        weak = {"src/routes.js": ROUTES + 'app.delete("/session/:id", (req, res) => {\n  // requireUser later\n  remove(req.params.id);\n});\n',
                "app/api/notes/route.ts": "export async function DELETE(req) {\n  await remove(req);\n}\n",
                "api.py": '@app.post("/pay")\ndef pay():\n    save()\n\n@app.get("/me")\n@login_required\ndef me():\n    show()\n'}
        with Project() as p:
            p.write(weak)
            self.assertEqual(p.leads(), [("NEW_ROUTE", "api.py", 1), ("NEW_ROUTE", "app/api/notes/route.ts", 1), ("NEW_ROUTE", "src/routes.js", 6)])

    def test_file_wide_check_counts(self):
        with Project() as p:
            p.write({"src/more.js": 'router.use(requireUser);\nrouter.post("/a", save);\n'})
            self.assertEqual(p.leads(), [])

    def test_removed_protection(self):
        with Project() as p:
            p.write({"src/routes.js": ROUTES.replace("requireUser, ", "")})
            self.assertIn(("PROTECTION_REMOVED", "src/routes.js", 0), p.leads())
        with Project() as p:
            p.write({"src/routes.js": ROUTES.replace("orders.filter(o => o.userId === req.user.id)", "orders")})
            self.assertIn(("PROTECTION_REMOVED", "src/routes.js", 0), p.leads())

    def test_other_removed_protection(self):
        for safe, weak in (("if (!user) return res.status(401).end();\n", ""), ("where company_id = ? and paid\n", "where paid\n"),
                           ("app.get('/a', currentUser, show);\n", "app.get('/a', show);\n"),
                           ("if (key !== process.env.HOOK_SECRET) return;\n", ""), ("res.cookie('s', id, { httpOnly: true });\n", "res.cookie('s', id);\n"),
                           ("a and s.expires_at > now()\n", "a\n"), ("express.json({ limit: '1mb' });\n", "express.json();\n")):
            with Project() as p:
                p.write({"src/x.js": safe})
                p.commit()
                p.write({"src/x.js": "// changed\n" + safe})
                self.assertEqual(p.leads(), [], safe)
                p.write({"src/x.js": weak})
                self.assertIn(("PROTECTION_REMOVED", "src/x.js", 0), p.leads(), safe)

    def test_moved_protection_is_fine(self):
        with Project() as p:
            os.remove(os.path.join(p.dir, "src/routes.js"))
            p.write({"src/orders.js": "// moved\n" + ROUTES.replace("eval(oldProblem);\n", "")})
            self.assertEqual(p.leads(), [])

    def test_security_tests_cannot_vanish(self):
        with Project() as p:
            os.remove(os.path.join(p.dir, "tests/orders.test.js"))
            p.write({"security-tests.json": json.dumps({"tests": [{"name": "one"}]})})
            self.assertEqual([x[:2] for x in p.leads()], [("SECURITY_TEST_REMOVED", "security-tests.json"), ("SECURITY_TEST_REMOVED", "tests/orders.test.js")])
        with Project() as p:
            p.write({"tests/orders.test.js": TEST.replace("test(", "test.skip(")})
            self.assertEqual(p.leads(), [("SECURITY_TEST_SKIPPED", "tests/orders.test.js", 2)])

    def test_new_copy_and_open_table(self):
        with Project() as p:
            p.write({"src/login_v2.js": "login();\n", "supabase/1.sql": "create table public.notes (id int);\n"})
            self.assertEqual(p.leads(), [("TABLE_NO_RLS", "supabase/1.sql", 1), ("NEW_COPY", "src/login_v2.js", 0)])

    def test_odd_lines_and_names(self):
        with Project() as p:
            p.write({"src/my page.js": "-- old\n++ x\neval(a);\n", "src/सेवा.js": "eval(a);\n"})
            self.assertEqual(p.leads(), [("EVAL", "src/my page.js", 3), ("EVAL", "src/सेवा.js", 1)])
            p.commit()
            p.write({"src/my page.js": "eval(b);\n", "src/सेवा.js": "ok();\neval(b);\n"})
            self.assertEqual(p.leads(), [("EVAL", "src/my page.js", 1), ("EVAL", "src/सेवा.js", 2)])

    def test_staged_base_subfolder_and_first_commit(self):
        with Project() as p:
            p.git("branch", "start")
            p.write({"src/a.js": "eval(a);\n"})
            self.assertEqual(p.leads("--staged"), [])
            self.assertEqual(p.leads(folder="src"), [("EVAL", "a.js", 1)])
            p.git("add", "-A")
            self.assertEqual(p.leads("--staged"), [("EVAL", "src/a.js", 1)])
            p.commit()
            self.assertEqual(p.leads(), [])
            self.assertEqual(p.leads("--base", "start"), [("EVAL", "src/a.js", 1)])
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "-C", d, "init", "-q"], check=True)
            with open(os.path.join(d, "a.js"), "w") as f:
                f.write("eval(a);\n")
            subprocess.run(["git", "-C", d, "add", "-A"], check=True, capture_output=True)
            r = subprocess.run([sys.executable, GUARD, d], capture_output=True, text=True, encoding="utf-8")
            self.assertIn("`a.js:1`", r.stdout, r.stderr)

    def test_accepting_a_warning_is_visible(self):
        with Project() as p:
            p.write({"src/a.js": "eval(a); // fixsafe-ignore: EVAL input is a constant\n"})
            self.assertEqual(p.leads(), [("NEW_IGNORE", "src/a.js", 1)])
            p.commit()
            p.write({"src/routes.js": "// fixsafe-ignore: PROTECTION_REMOVED the gateway checks login now\n" + ROUTES.replace("requireUser, ", "")})
            self.assertEqual({x[0] for x in p.leads()}, {"NEW_IGNORE"})

    def test_sarif_paths_start_at_the_repository(self):
        with Project() as p, tempfile.TemporaryDirectory() as d:
            p.write({"src/a b.js": "eval(a);\n"})
            out = os.path.join(d, "o.sarif")
            p.run("--sarif", out, folder="src")
            with open(out, encoding="utf-8") as f:
                result = json.load(f)["runs"][0]["results"][0]
            self.assertEqual(result["locations"][0]["physicalLocation"]["artifactLocation"]["uri"], "src/a%20b.js")

    def test_exit_codes_and_masking(self):
        key = "sk_" + "live_" + "a1B2c3D4e5F6g7H8i9J0k1L2"
        with Project() as p:
            p.write({"src/pay.js": 'const k = "%s";\n' % key})
            r = p.run("--fail-on", "high")
            self.assertEqual(r.returncode, 1)
            self.assertNotIn(key, r.stdout)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(subprocess.run([sys.executable, GUARD, d], capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
