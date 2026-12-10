"""Unit test: push-as-app.py pushes with the App's token in a one-off `-c http.extraheader`, never in .git/config or a
saved remote URL; --force leases on the branch's current commit; with no App it is a plain `git push origin`. A fake
`git` on PATH records each argv and runs the real one; the "remote" is a local bare repository; no network.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import base64
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PUSH = os.path.join(HERE, "..", "scripts", "push-as-app.py")
sys.path.insert(0, HERE)
import fake_app  # noqa: E402

REAL_GIT = shutil.which("git")


def git(d, *a):
    return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, check=True).stdout.strip()


class PushAsApp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="push-as-app-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.app = fake_app.FakeApp(self.tmp)
        self.addCleanup(self.app.close)
        self.base = os.path.join(self.tmp, "hub")  # APPZ_GIT_BASE: <base>/acme/tally.git is a bare repo
        self.bare = os.path.join(self.base, "acme", "tally.git")
        subprocess.run(["git", "init", "-q", "--bare", self.bare], check=True)
        self.repo = os.path.join(self.tmp, "repo")
        subprocess.run(["git", "init", "-q", "-b", "main", self.repo], check=True)
        git(self.repo, "config", "user.name", "t")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "remote", "add", "origin", self.bare)
        self.commit("one")
        git(self.repo, "checkout", "-q", "-b", "task/m1-t1")
        bin_ = os.path.join(self.tmp, "bin")
        os.makedirs(bin_)
        self.log = os.path.join(self.tmp, "git.log")
        fake = os.path.join(bin_, "git")
        with open(fake, "w", encoding="utf-8") as f:
            f.write(f'#!{sys.executable}\nimport json,os,sys\n'
                    f'open({self.log!r},"a").write(json.dumps([sys.argv[1:],'
                    f'[os.environ.get(k) for k in ("GIT_CONFIG_COUNT","GIT_CONFIG_KEY_0","GIT_CONFIG_VALUE_0")]])+"\\n")\n'
                    f'os.execv({REAL_GIT!r},[{REAL_GIT!r}]+sys.argv[1:])\n')
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IXUSR)
        self.env = {**os.environ, "PATH": bin_ + os.pathsep + os.environ["PATH"], "APPZ_GIT_BASE": self.base,
                    **self.app.env()}

    def commit(self, msg):
        with open(os.path.join(self.repo, "f.txt"), "a", encoding="utf-8") as f:
            f.write(msg + "\n")
        git(self.repo, "add", "f.txt")
        git(self.repo, "commit", "-q", "-m", msg)

    def run_push(self, *extra, env=None):
        p = subprocess.run([sys.executable, PUSH, self.repo, "acme/tally", "task/m1-t1", *extra], capture_output=True,
                           text=True, env=env or self.env)
        return p.returncode, p.stdout.splitlines(), p.stdout + p.stderr

    def calls(self):
        """Each git run: its argv and the GIT_CONFIG_COUNT, _KEY_0 and _VALUE_0 it got."""
        with open(self.log, encoding="utf-8") as f:
            return [json.loads(l) for l in f.read().splitlines()]

    def argvs(self):
        return [argv for argv, _ in self.calls()]

    def pushes(self):
        return [a for a in self.argvs() if "push" in a]

    def test_the_token_is_in_a_one_off_header_and_nowhere_saved(self):
        code, out, everything = self.run_push()
        self.assertEqual((code, out), (0, ["Push: task/m1-t1 to acme/tally as acme-bot[bot]", "FAILS: 0"]))
        self.assertEqual(git(self.bare, "rev-parse", "task/m1-t1"), git(self.repo, "rev-parse", "HEAD"))
        header = "AUTHORIZATION: basic " + base64.b64encode(f"x-access-token:{fake_app.TOKEN}".encode()).decode()
        # the header reaches git through its environment, never its argv, where any local process could read it
        self.assertEqual([c for c in self.calls() if "push" in c[0]],
                         [[["-C", self.repo, "push", f"{self.base}/acme/tally.git",
                            "refs/heads/task/m1-t1:refs/heads/task/m1-t1"], ["1", "http.extraheader", header]]])
        for argv in self.argvs():
            self.assertFalse(any(header.split()[-1] in a for a in argv), argv)
        for path in (os.path.join(self.repo, ".git", "config"), os.path.join(self.bare, "config")):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn(fake_app.TOKEN, text)
            self.assertNotIn(header.split()[-1], text)
        self.assertEqual(git(self.repo, "remote", "get-url", "origin"), self.bare)  # the saved remote is untouched
        self.assertNotIn(fake_app.TOKEN, everything)

    def test_force_leases_on_the_current_commit(self):
        self.run_push()
        old = git(self.bare, "rev-parse", "task/m1-t1")
        git(self.repo, "commit", "-q", "--amend", "-m", "rewritten")
        code, out, _ = self.run_push("--force")
        self.assertEqual(code, 0)
        self.assertEqual(git(self.bare, "rev-parse", "task/m1-t1"), git(self.repo, "rev-parse", "HEAD"))
        self.assertIn(f"--force-with-lease=refs/heads/task/m1-t1:{old}", self.pushes()[-1])
        self.assertNotIn("--force", [a for a in self.pushes()[-1]])

    def test_without_an_app_it_is_a_plain_push_to_origin(self):
        env = {**self.env, "APPZ_APP": os.path.join(self.tmp, "nope.json")}
        code, out, _ = self.run_push(env=env)
        self.assertEqual((code, out), (0, ["Push: task/m1-t1 to acme/tally as the git user (no App)", "FAILS: 0"]))
        self.assertEqual(self.pushes(), [["-C", self.repo, "push", "origin",
                                          "refs/heads/task/m1-t1:refs/heads/task/m1-t1"]])
        self.assertTrue(git(self.bare, "rev-parse", "task/m1-t1"))


if __name__ == "__main__":
    unittest.main()
