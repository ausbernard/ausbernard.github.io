#!/usr/bin/env python3
"""End-to-end tests for .githooks/pre-push.

Each test builds a throwaway repo with a bare "remote", installs the hook,
and runs real `git push` commands against it.

Run: python3 .githooks/test_pre_push.py

Fake secrets are assembled at runtime so this file never contains a
string that looks like a real credential.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

HOOK = os.environ.get("PRE_PUSH_HOOK") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "pre-push")

FAKE_TOKEN = "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"
FAKE_EMAIL = "someone" + "@" + "gmail.com"
PUBLIC_IP = ".".join(["8", "8", "4", "4"])
PROMPT = "alice" + "@" + "kali:~$ ls"


class HookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pre-push-test-")
        self.remote = os.path.join(self.tmp, "remote.git")
        self.repo = os.path.join(self.tmp, "repo")
        subprocess.run(["git", "init", "-q", "--bare", self.remote], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", self.repo], check=True)
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("config", "commit.gpgsign", "false")
        self.git("remote", "add", "origin", self.remote)
        hooks = os.path.join(self.repo, ".githooks")
        os.makedirs(hooks)
        shutil.copy(HOOK, os.path.join(hooks, "pre-push"))
        os.chmod(os.path.join(hooks, "pre-push"), 0o755)
        with open(os.path.join(hooks, "private-terms.txt"), "w", encoding="utf-8") as fh:
            fh.write("# a comment\n   # an indented comment\nSecretCorp\nAcme Inc.\nZORBLAX\n")
        self.git("config", "core.hooksPath", ".githooks")
        # The base commit is pushed without the hook so every test starts clean.
        self.commit("index.html", "<p>hello</p>\n", "base")
        self.git("push", "-q", "--no-verify", "-u", "origin", "main")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def git(self, *args, check=True):
        return subprocess.run(
            ["git", *args], cwd=self.repo, capture_output=True, text=True, check=check
        )

    def commit(self, path, content, msg):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(content)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)

    def push(self, *args):
        r = self.git("push", *(args or ("origin", "HEAD")), check=False)
        return r.returncode, r.stderr

    def assertBlocked(self, *expected_in_output):
        code, err = self.push()
        self.assertNotEqual(code, 0, "push should have been blocked")
        self.assertIn("pre-push: blocked", err)
        for text in expected_in_output:
            self.assertIn(text, err)
        return err

    def assertAllowed(self):
        code, err = self.push()
        self.assertEqual(code, 0, f"push should have been allowed:\n{err}")

    # --- basics -------------------------------------------------------------

    def test_clean_push_is_allowed(self):
        self.commit("writing/post.html", "<p>Loopback is 127.0.0.1 and my lab is 192.168.64.1.</p>\n", "post")
        self.assertAllowed()

    def test_public_ip_is_blocked(self):
        self.commit("writing/post.html", f"<p>my ip is {PUBLIC_IP}</p>\n", "post")
        self.assertBlocked("public IP address")

    def test_each_pattern_is_blocked(self):
        cases = {
            "GitHub token": f"token {FAKE_TOKEN}",
            "email address": f"mail {FAKE_EMAIL}",
            "shell prompt (user@host)": PROMPT,
            "MAC address": "mac " + ":".join(["aa", "bb", "cc", "dd", "ee", "ff"]),
            "private key": "-----BEGIN " + "RSA PRIVATE KEY-----",
        }
        for name, line in cases.items():
            with self.subTest(name):
                self.commit("writing/post.html", line + "\n", name)
                self.assertBlocked(name)
                self.git("reset", "-q", "--hard", "origin/main")

    def test_allowed_emails_pass(self):
        self.commit("writing/post.html", "<p>noreply@example.com and bot@example.com</p>\n", "post")
        self.assertAllowed()

    # --- review fix #2: every commit is scanned, not just the end state -----

    def test_secret_added_then_removed_in_same_push_is_blocked(self):
        self.commit("writing/post.html", f"token {FAKE_TOKEN}\n", "add secret")
        self.commit("writing/post.html", "nothing to see\n", "remove secret")
        self.assertBlocked("GitHub token")

    # --- review fix #1: new branches are scanned even without a main branch -

    def test_new_branch_without_main_is_still_scanned(self):
        self.git("checkout", "-q", "--orphan", "trunk")
        self.git("rm", "-q", "-rf", "--cached", "index.html")
        os.remove(os.path.join(self.repo, "index.html"))
        self.commit("writing/post.html", f"<p>{PUBLIC_IP}</p>\n", "orphan")
        code, err = self.push("origin", "trunk")
        self.assertNotEqual(code, 0)
        self.assertIn("public IP address", err)

    def test_new_branch_only_scans_commits_not_on_remote(self):
        # Already-pushed content isn't re-flagged when a new branch is pushed.
        self.commit("writing/old.html", f"<p>{PUBLIC_IP}</p>\n", "old")
        self.git("push", "-q", "--no-verify", "origin", "main")
        self.git("checkout", "-q", "-b", "feature")
        self.commit("writing/new.html", "<p>clean</p>\n", "new")
        code, err = self.push("origin", "feature")
        self.assertEqual(code, 0, err)

    def test_unknown_remote_commit_fails_closed(self):
        other = os.path.join(self.tmp, "other")
        subprocess.run(["git", "clone", "-q", self.remote, other], check=True)
        for k, v in (("user.email", "o@example.com"), ("user.name", "O")):
            subprocess.run(["git", "config", k, v], cwd=other, check=True)
        with open(os.path.join(other, "x.html"), "w") as fh:
            fh.write("x\n")
        subprocess.run(["git", "add", "-A"], cwd=other, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "other"], cwd=other, check=True)
        subprocess.run(["git", "push", "-q", "origin", "main"], cwd=other, check=True)
        self.commit("writing/post.html", "<p>clean</p>\n", "mine")
        code, err = self.push("--force", "origin", "main")
        self.assertNotEqual(code, 0)
        self.assertIn("git fetch", err)

    # --- review fix #3: unusual filenames are still scanned -----------------

    def test_quoted_and_unicode_filenames_are_scanned(self):
        for name in ('writing/we"ird.html', "writing/café notes.html", "writing/tab\there.html"):
            with self.subTest(name):
                self.commit(name, f"<p>{PUBLIC_IP}</p>\n", "odd name")
                self.assertBlocked("public IP address")
                self.git("reset", "-q", "--hard", "origin/main")

    def test_added_line_starting_with_plus_signs_is_scanned(self):
        # In a diff this line shows as "+++ ...", which must not be mistaken for a file header.
        self.commit("writing/post.html", f"++ {PUBLIC_IP}\n", "plus")
        self.assertBlocked("public IP address")

    # --- review fix #4: private terms ---------------------------------------

    def test_private_terms(self):
        cases = [
            ("Joining SecretCorp soon", True),
            ("we used acme inc. for this", True),   # punctuation in the term
            ("my zorblax meeting", True),           # case-insensitive
            ("a zorblaxian idea", False),           # not inside a longer word
            ("a comment", False),                   # comment lines aren't terms
            ("an indented comment", False),
        ]
        for line, blocked in cases:
            with self.subTest(line):
                self.commit("writing/post.html", line + "\n", "term")
                code, err = self.push()
                self.assertEqual(code != 0, blocked, err)
                self.git("reset", "-q", "--hard", "origin/main")

    # --- review fix #6: matches are never echoed in full --------------------

    def test_output_never_shows_full_matches(self):
        self.commit(
            "writing/post.html",
            f"{FAKE_TOKEN}\n{FAKE_EMAIL}\nSecretCorp\n{PROMPT}\n{PUBLIC_IP}\n",
            "lots",
        )
        err = self.assertBlocked("GitHub token", "email address", "private term")
        for secret in (FAKE_TOKEN, FAKE_EMAIL, "SecretCorp", PROMPT, PUBLIC_IP):
            self.assertNotIn(secret, err)
        self.assertIn(FAKE_TOKEN[:4], err)  # masked, still recognizable
        self.assertIn("[hidden]", err)

    def test_output_names_commit_file_and_line(self):
        self.commit("writing/post.html", f"line one\nline two\n{PUBLIC_IP}\n", "post")
        sha = self.git("rev-parse", "--short=7", "HEAD").stdout.strip()
        self.assertBlocked(f"{sha} writing/post.html:3:")

    # --- other behavior ------------------------------------------------------

    def test_hook_directory_is_not_scanned(self):
        self.commit(".githooks/notes.txt", f"{FAKE_TOKEN}\n", "hook notes")
        self.assertAllowed()

    def test_removed_lines_are_not_flagged(self):
        self.commit("writing/old.html", f"<p>{PUBLIC_IP}</p>\n", "old")
        self.git("push", "-q", "--no-verify", "origin", "main")
        self.commit("writing/old.html", "<p>gone</p>\n", "remove it")
        self.assertAllowed()

    def test_clean_merge_is_allowed(self):
        self.git("checkout", "-q", "-b", "feature")
        self.commit("writing/a.html", "<p>a</p>\n", "a")
        self.git("checkout", "-q", "main")
        self.commit("writing/b.html", "<p>b</p>\n", "b")
        self.git("merge", "-q", "--no-edit", "feature")
        self.assertAllowed()

    def test_secret_added_while_resolving_merge_is_blocked(self):
        self.commit("writing/post.html", "one\n", "start")
        self.git("push", "-q", "--no-verify", "origin", "main")
        self.git("checkout", "-q", "-b", "feature")
        self.commit("writing/post.html", "feature\n", "feature side")
        self.git("checkout", "-q", "main")
        self.commit("writing/post.html", "main\n", "main side")
        self.git("merge", "-q", "feature", check=False)  # conflicts
        with open(os.path.join(self.repo, "writing/post.html"), "w") as fh:
            fh.write(f"resolved {PUBLIC_IP}\n")
        self.git("add", "-A")
        self.git("commit", "-q", "--no-edit")
        self.assertBlocked("public IP address")

    def test_deleting_a_branch_is_allowed(self):
        self.git("push", "-q", "--no-verify", "origin", "main:old")
        code, err = self.push("origin", "--delete", "old")
        self.assertEqual(code, 0, err)


if __name__ == "__main__":
    unittest.main(verbosity=2)
