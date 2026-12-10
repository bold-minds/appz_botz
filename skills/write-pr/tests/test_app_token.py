"""Unit test: app_token.py mints a token for ONE repository (the installation of the repo's owner, a body naming only
that repository, a JWT signed with the App's key), says "none" with no config, never prints the token unless --env,
and app_identity.py sets the repo's local git identity to the bot. A fake App API on localhost; no network.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
sys.path.insert(0, HERE)
import fake_app  # noqa: E402


class AppToken(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="app-token-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.app = fake_app.FakeApp(self.tmp)
        self.addCleanup(self.app.close)

    def run_py(self, script, *args, env=None):
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], capture_output=True, text=True,
                           env={**os.environ, **(env or self.app.env())})
        return p.returncode, p.stdout.splitlines(), p.stdout + p.stderr

    def test_requests_only_the_one_repository(self):
        code, out, _ = self.run_py("app_token.py", "acme/tally")
        self.assertEqual((code, out), (0, ["App: acme-bot[bot] can act on acme/tally"]))
        mint = [r for r in self.app.requests if r["method"] == "POST"]
        self.assertEqual([(r["path"], r["body"]) for r in mint],
                         [("/app/installations/8/access_tokens", {"repositories": ["tally"]})])
        self.assertTrue(all(r["jwt_ok"] for r in self.app.requests))

    def test_prints_the_token_only_with_env(self):
        _, _, everything = self.run_py("app_token.py", "acme/tally")
        self.assertNotIn(fake_app.TOKEN, everything)
        code, out, _ = self.run_py("app_token.py", "acme/tally", "--env")
        self.assertEqual(out[-1], f"GH_TOKEN={fake_app.TOKEN}")

    def test_no_config_means_no_app(self):
        code, out, _ = self.run_py("app_token.py", "acme/tally", env={"APPZ_APP": os.path.join(self.tmp, "nope.json")})
        self.assertEqual((code, out), (0, ["App: none"]))

    def test_an_owner_without_the_app_fails(self):
        code, out, _ = self.run_py("app_token.py", "elsewhere/tally")
        self.assertEqual((code, out), (1, ["FAIL app: acme-bot isn't installed on elsewhere"]))

    def test_identity_is_the_bot(self):
        repo = os.path.join(self.tmp, "repo")
        subprocess.run(["git", "init", "-q", repo], check=True)
        code, out, _ = self.run_py("app_identity.py", repo)
        email = f"{fake_app.BOT_ID}+acme-bot[bot]@users.noreply.github.com"
        self.assertEqual((code, out), (0, [f"Identity: acme-bot[bot] {email}"]))
        got = subprocess.run(["git", "-C", repo, "config", "--local", "--get-regexp", r"^user\."], capture_output=True,
                             text=True).stdout.splitlines()
        self.assertEqual(sorted(got), sorted([f"user.name acme-bot[bot]", f"user.email {email}"]))

    def test_identity_with_no_app_changes_nothing(self):
        repo = os.path.join(self.tmp, "repo")
        subprocess.run(["git", "init", "-q", repo], check=True)
        code, out, _ = self.run_py("app_identity.py", repo, env={"APPZ_APP": os.path.join(self.tmp, "nope.json")})
        self.assertEqual((code, out), (0, ["Identity: none"]))
        p = subprocess.run(["git", "-C", repo, "config", "--local", "--get", "user.name"], capture_output=True)
        self.assertNotEqual(p.returncode, 0)


if __name__ == "__main__":
    unittest.main()
