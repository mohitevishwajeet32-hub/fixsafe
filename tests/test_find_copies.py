import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(__file__), "..", "skills", "fixsafe", "scripts", "find_copies.py")
BODY = "\n".join("export const value_%d = compute(%d, options);" % (i, i) for i in range(12)) + "\n"


def run(files):
    with tempfile.TemporaryDirectory() as d:
        for p, t in files.items():
            full = os.path.join(d, p)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(t)
        r = subprocess.run([sys.executable, TOOL, d, "--json"], capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)["groups"]


class FindCopies(unittest.TestCase):
    def test_version_names(self):
        for name in ("login_v2.js", "login-old.js", "loginFixed.js", "new_login.js", "login (1).js",
                     "login copy.js", "login_final_v3.js", "login.js.bak"):
            got = run({"src/login.js": "a", "src/" + name: "b"})
            self.assertEqual(len(got), 1, name)

    def test_same_content_other_name(self):
        got = run({"src/cart.js": BODY, "lib/basket.js": BODY + "export const extra_value = 1;\n"})
        self.assertEqual(len(got), 1)
        self.assertIn("92%", got[0]["why"][0])

    def test_shows_which_copy_is_used(self):
        got = run({"src/login.js": BODY, "src/login_v2.js": BODY, "src/start.js": 'import x from "./login_v2";\n'})[0]
        self.assertEqual(got["mentioned_in"]["src/login_v2.js"], ["src/start.js"])
        self.assertEqual(got["mentioned_in"]["src/login.js"], [])

    def test_normal_project_is_quiet(self):
        self.assertEqual(run({
            "api/v1/users.js": "one", "api/v2/users.js": "two", "app/orders/new.jsx": "x", "app/orders/index.jsx": "y",
            "src/renew.js": "z", "src/BrandNew.kt": "k", "src/a.js": BODY, "src/b.js": "export default 1;\n"}), [])


if __name__ == "__main__":
    unittest.main()
