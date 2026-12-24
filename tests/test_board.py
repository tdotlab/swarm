"""python -m unittest discover tests   (no models, no network)"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills/swarm/scripts/board.py"
spec = importlib.util.spec_from_file_location("board", SCRIPT)
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)


class Pure(unittest.TestCase):
    def test_mentions(self):
        self.assertEqual(board.mentions("@Parser and @judge, see #4. @parser again"), ["parser", "judge"])
        self.assertEqual(board.mentions("mail a@b.com, @types/node, src/@x, `@code`\n```\n@fenced\n```"), [])
        self.assertEqual(board.mentions("ping @fix-1."), ["fix-1"])

    def test_covers(self):
        for claim, name, want in [("src/a.js", "src/a.js", True), ("src/**", "src/x/y.js", True), ("src/*.js", "src/x/y.js", False),
                                  ("**/*.js", "a.js", True), ("src", "src/a.js", True), ("src", "srcs/a.js", False),
                                  ("f[!ab].txt", "fc.txt", True), ("f[!ab].txt", "fa.txt", False), ("a.c", "abc", False)]:
            self.assertEqual(board.covers(claim, name), want, (claim, name))

    def test_overlaps(self):
        for a, b, want in [("src/a.js", "src/a.js", True), ("src/a.js", "src/b.js", False), ("src/**", "src/a.js", True),
                           ("src/**", "tests/**", False), ("src/*.js", "src/*.css", False), ("**/*.js", "src/**", True),
                           ("docs", "docs/x.md", True), ("**/*.md", "docs", True), ("src/**/a.js", "src", True)]:
            self.assertEqual(board.overlaps(a, b), want, (a, b))
            self.assertEqual(board.overlaps(b, a), want, (b, a))

    def test_text_can_come_after_options(self):
        self.assertEqual(board.text_first(["add", "w", "--owns", "a.py", "the brief"]), ["add", "w", "the brief", "--owns", "a.py"])
        self.assertEqual(board.text_first(["show", "--follow", "--since", "3"]), ["show", "--follow", "--since", "3"])

    def test_claims_stay_inside(self):
        for bad in ("../x", "/etc", "C:\\x", "a/../../b", "~/x"):
            with self.assertRaises(board.Refused):
                board.clean_claim(bad, Path("."))


class Run(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="swarm test "))  # the space is deliberate
        self.addCleanup(shutil.rmtree, self.root, True)
        self.call(SCRIPT, "new", "job", "--goal", "Do the thing", "--project", str(self.root))
        self.copy = self.root / ".swarm/job/board.py"

    def call(self, script, *args, ok=True, stdin=None):
        r = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8", input=stdin, cwd=self.root)
        self.assertEqual(r.returncode, 0 if ok else 1, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return r.stdout

    def b(self, *args, **k):
        return self.call(self.copy, *args, **k)

    def write(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def test_whole_run(self):
        self.assertIn("no agent yet", self.b("add", "parser", "Write a.py", "--owns", "a.py"))
        self.b("add", "judge", "Break it", "--role", "verifier")
        self.assertIn("overlaps", self.b("add", "other", "x", "--owns", "*.py", ok=False))
        joined = self.b("join", "--as", "parser")
        for want in ("Write a.py", "Do the thing", "Change only what you own: a.py", '"post" to @judge'):
            self.assertIn(want, joined)
        self.write("a.py", "print(1)")
        self.b("post", "--as", "parser", "@judge it prints 1")
        self.assertIn("no agent running: @judge", self.b("wait", "--as", "lead", "--seconds", "5"))
        self.assertIn("it prints 1", self.b("join", "--as", "judge"))
        self.b("verdict", "fail", "--as", "judge", "--on", "parser", "should print 2")
        self.assertIn("should print 2", self.b("wait", "--as", "parser", "--seconds", "5"))
        self.write("a.py", "print(2)")
        self.b("post", "--as", "parser", "@judge fixed")
        self.assertIn("fixed", self.b("wait", "--as", "judge", "--seconds", "5"))
        self.b("verdict", "pass", "--problems", "none", "--as", "judge", "--on", "parser", "ran it, prints 2")
        self.assertIn("Your work passed", self.b("wait", "--as", "parser", "--seconds", "5"))
        self.assertIn("ran it", self.b("wait", "--as", "lead", "--seconds", "5"))
        self.assertIn("still working", self.b("done", "It works", ok=False))
        self.b("leave", "--as", "judge")
        out = self.b("done", "It works")
        self.assertIn("Every changed file belonged to someone", out)
        self.assertNotIn("checked", out)
        self.assertIn("finished", self.b("wait", "--as", "judge", ok=False))
        self.assertIn("#1", self.b("show"))

    def test_done_reports_stale_pass_and_strays(self):
        self.b("add", "w", "x", "--owns", "a.py")
        self.b("add", "judge", "x", "--role", "verifier")
        self.b("join", "--as", "w")
        self.write("a.py", "1")
        self.b("join", "--as", "judge")
        self.b("verdict", "pass", "--problems", "none", "--as", "judge", "--on", "w", "fine")
        self.write("a.py", "2")
        self.write("stray.txt", "x")
        self.b("leave", "--as", "w", "@lead bye")
        self.b("leave", "--as", "judge", "@lead bye")
        out = self.b("done", "ok")
        self.assertIn("changed since a verifier last checked", out)
        self.assertIn("stray.txt", out)

    def checked_worker(self):
        self.b("add", "w", "x", "--owns", "a.py")
        self.b("add", "judge", "x", "--role", "verifier")
        self.b("join", "--as", "w")
        self.write("a.py", "1")
        self.b("join", "--as", "judge")

    def test_a_pass_cannot_hide_a_problem(self):
        self.checked_worker()
        verdict = ("verdict", "pass", "--as", "judge", "--on", "w")
        self.assertIn("--problems some", self.b(*verdict, "all good", ok=False))
        for text in ("Works. Nit only: unused name", "Note, not a fail: prints inf", "Minor non-blocking note", "Note only: takes 01"):
            self.assertIn("Not recorded", self.b(*verdict, "--problems", "none", text, ok=False))
        self.b(*verdict, "--problems", "some", "prints inf for huge numbers")
        out = self.b("wait", "--as", "lead", "--seconds", "3")
        self.assertIn("prints inf", out)
        self.assertIn("accept w", out)
        self.assertIn("Nothing yet", self.b("wait", "--as", "w", "--seconds", "1"))
        self.b("accept", "w", "nobody types 400 digits")
        self.assertIn("Your work passed", self.b("wait", "--as", "w", "--seconds", "3"))
        self.b("leave", "--as", "judge")
        self.assertIn("nobody types 400 digits", self.b("done", "ok"))

    def test_a_fail_or_changed_files_cannot_be_accepted(self):
        self.checked_worker()
        self.b("verdict", "fail", "--as", "judge", "--on", "w", "broken")
        self.assertIn("nothing to accept", self.b("accept", "w", "fine", ok=False))
        self.b("verdict", "pass", "--problems", "some", "--as", "judge", "--on", "w", "odd")
        self.write("a.py", "2")
        self.assertIn("nothing to accept", self.b("accept", "w", "fine", ok=False))

    def test_drafts_are_used_once_and_kept_when_refused(self):
        notes = ".swarm/job/notes/"
        self.write(notes + "w.txt", 'Brief with "quotes" and `ticks`')
        self.b("add", "w")
        self.assertIn('Brief with "quotes" and `ticks`', self.b("join", "--as", "w"))
        draft = self.root / notes / "w/draft.txt"
        self.write(notes + "w/draft.txt", '@nope "hello"')
        self.b("post", "--as", "w", ok=False)
        self.assertTrue(draft.exists())
        self.write(notes + "w/draft.txt", '@lead "hello"')
        self.b("post", "--as", "w")
        self.assertFalse(draft.exists())
        self.assertIn('"hello"', self.b("wait", "--as", "lead", "--seconds", "3"))
        self.assertIn("draft.txt", self.b("post", "--as", "w", ok=False))

    def test_wait_wakes_on_a_post(self):
        self.b("add", "w", "x")
        self.b("join", "--as", "w")
        threading.Timer(1.5, lambda: self.b("post", "--as", "lead", "@w hello there")).start()
        t = time.time()
        self.assertIn("hello there", self.b("wait", "--as", "w", "--seconds", "20"))
        self.assertLess(time.time() - t, 12)

    def test_unnamed_goes_to_lead_and_unknown_is_refused(self):
        self.b("add", "w", "x")
        self.b("join", "--as", "w")
        self.assertIn("to @lead", self.b("post", "--as", "w", "all good"))
        self.assertIn("nobody here is called @nope", self.b("post", "--as", "w", "@nope hi", ok=False))

    def test_restarted_member_gets_its_past(self):
        self.b("add", "w", "x", "--owns", "a.py")
        self.b("join", "--as", "w")
        self.b("post", "--as", "w", "halfway through")
        self.b("ended", "w")
        self.b("post", "--as", "lead", "@w finish it")
        out = self.b("join", "--as", "w")
        self.assertIn("halfway through", out)
        self.assertIn("finish it", out)

    def test_asks_once_then_gives_the_agent_time(self):
        self.b("add", "w", "x", "--owns", "a.py")
        self.b("add", "judge", "x", "--role", "verifier")
        self.b("join", "--as", "w")
        self.assertIn("already has an agent", self.b("join", "--as", "w", ok=False))
        self.b("post", "--as", "w", "@judge ready")
        self.assertIn("no agent running: @judge", self.b("wait", "--as", "lead", "--seconds", "3"))
        again = self.b("wait", "--as", "lead", "--seconds", "2")
        self.assertIn("Nothing for you yet", again)
        self.assertNotIn("no agent running: @judge", again)

    def test_idle_member_is_let_go(self):
        self.b("add", "w", "x")
        self.b("join", "--as", "w")
        for _ in range(board.EMPTY_WAITS - 1):
            self.assertIn("again", self.b("wait", "--as", "w", "--seconds", "1"))
        self.assertIn("Stop here", self.b("wait", "--as", "w", "--seconds", "1"))
        self.assertIn("nobody moves until you act", self.b("wait", "--as", "lead", "--seconds", "3"))

    def test_text_from_stdin_and_odd_characters(self):
        self.b("add", "w", "--file", "-", stdin='Quotes " and \u201ccurly\u201d and $HOME\nline two')
        self.assertIn('\u201ccurly\u201d and $HOME\nline two', self.b("join", "--as", "w"))

    def test_drop_frees_files_and_user_can_post(self):
        self.b("add", "w", "x", "--owns", "a.py")
        self.b("drop", "w")
        self.b("add", "w2", "x", "--owns", "a.py")
        self.assertIn("removed", self.b("post", "--as", "w", "hi", ok=False))
        self.b("post", "--as", "user", "@w2 use tabs")
        self.assertIn("use tabs", self.b("wait", "--as", "w2", "--seconds", "3"))

    def test_many_at_once(self):
        for i in range(6):
            self.b("add", f"w{i}", "x")
        with ThreadPoolExecutor(12) as pool:
            list(pool.map(lambda n: self.b("post", "--as", f"w{n % 6}", f"note {n}"), range(36)))
        numbers = [int(n) for n in re.findall(r"^#(\d+) ", self.b("show"), re.M)]
        self.assertEqual(numbers, list(range(1, 43)))  # 6 briefs, 36 posts, none lost


if __name__ == "__main__":
    unittest.main()
