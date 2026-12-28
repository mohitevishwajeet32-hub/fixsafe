import json
import os
import re
import shutil
import socket
import time
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

TOOL = os.path.join(os.path.dirname(__file__), "..", "skills", "fixsafe", "scripts", "attack_test.py")
NORMAL = {"name": "owner", "kind": "normal", "as": "A", "request": "GET /me", "status": 200, "save": {"id": "note.0.id"}}


class App(BaseHTTPRequestHandler):
    def do_GET(self):
        who = self.headers.get("Authorization")
        code, body = 404, {}
        if self.path == "/me":
            code, body = (200, {"note": [{"id": 7}]}) if who == "Bearer secret-a" else (401, {})
        elif self.path == "/open/7":
            code, body = 200, {"text": "private"}
        elif self.path == "/closed/7":
            code = 403
        elif self.path == "/broken":
            code = 500
        elif self.path == "/away":
            code = 302
        self.send_response(code)
        if code == 302:
            self.send_header("Location", "/open/7")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *_):
        pass


class AttackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), App)
        cls.url = "http://127.0.0.1:%d" % cls.server.server_port
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def run_tests(self, *tests, url=None, token="secret-a", args=()):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "security-tests.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"base_url": url or self.url, "users": {"A": {"Authorization": "Bearer ${T_A}"}}, "tests": tests}, f)
            env = {**os.environ, "T_A": token}
            return subprocess.run([sys.executable, TOOL, path, *args], capture_output=True, text=True, encoding="utf-8", env=env)

    def attack(self, request, **more):
        return {"name": "attack", "kind": "attack", "request": request, **(more or {"status": [401, 403, 404]})}

    def test_blocked_and_open(self):
        self.assertEqual(self.run_tests(NORMAL, self.attack("GET /closed/{{id}}")).returncode, 0)
        r = self.run_tests(NORMAL, self.attack("GET /open/{{id}}"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("got status 200", r.stdout)
        self.assertEqual(self.run_tests(NORMAL, self.attack("GET /open/{{id}}", not_contains=["private"])).returncode, 1)

    def test_server_error_and_redirect_are_not_a_pass(self):
        self.assertEqual(self.run_tests(NORMAL, self.attack("GET /broken", not_contains=["private"])).returncode, 1)
        self.assertEqual(self.run_tests(NORMAL, self.attack("GET /away", status=403)).returncode, 1)

    def test_nothing_proved(self):
        for r in (self.run_tests(self.attack("GET /closed/7")),                # no normal test
                  self.run_tests(NORMAL, url="http://127.0.0.1:9"),            # app not running
                  self.run_tests(NORMAL, token=""),                            # login not set
                  self.run_tests({**NORMAL, "status": None}),                  # nothing expected
                  self.run_tests(NORMAL, url="https://shop.example.com"),      # not a test copy
                  self.run_tests(NORMAL, url="http://127.0.0.1@shop.example.com")):
            self.assertEqual(r.returncode, 2, r.stdout)

    @unittest.skipUnless(shutil.which("node"), "needs Node.js")
    def test_sample_shop(self):
        shop = os.path.join(os.path.dirname(__file__), "..", "examples", "weak-shop")
        env = {**os.environ, "WEBHOOK_SECRET": "test-only", "TEST_USER_A": "ta", "TEST_USER_B": "tb"}
        for name, code in (("after.js", 0), ("before.js", 1)):
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            start = "require(process.argv[1]).listen(%d, '127.0.0.1')" % port
            app = subprocess.Popen(["node", "-e", start, os.path.abspath(os.path.join(shop, name))], env=env, stderr=subprocess.DEVNULL)
            try:
                for _ in range(100):
                    with socket.socket() as s:
                        if s.connect_ex(("127.0.0.1", port)) == 0:
                            break
                    time.sleep(0.1)
                r = subprocess.run([sys.executable, TOOL, os.path.join(shop, "security-tests.json"), "--base-url", "http://127.0.0.1:%d" % port],
                                   capture_output=True, text=True, encoding="utf-8", env=env)
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                self.assertEqual(len(re.findall(r"^FAIL", r.stdout, re.M)), 6 * code)
            finally:
                app.kill()
                app.wait()

    def test_login_is_never_printed(self):
        r = self.run_tests(NORMAL, self.attack("GET /open/{{id}}"))
        self.assertNotIn("secret-a", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
