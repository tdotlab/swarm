"""python -m unittest discover tests   (no models, no network)"""
import importlib.util
import json
import os
import re
import shutil
import sqlite3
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
        self.assertIn("Every changed file is inside someone's claim", out)
        self.assertNotIn("The board can't tell who did it", out)  # nobody's own edits are reported
        self.assertNotIn("checked", out)
        self.assertIn("finished", self.b("wait", "--as", "judge", ok=False))
        self.assertIn("#1", self.b("show"))

    def asleep(self, name):
        """Start a member's "wait" and return once the board sees it sleeping."""
        p = subprocess.Popen([sys.executable, str(self.copy), "wait", "--as", name, "--seconds", "30"],
                             stdout=subprocess.PIPE, text=True, encoding="utf-8", cwd=self.root)
        self.addCleanup(p.stdout.close)  # cleanups run last first: kill, reap, close
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        end = time.time() + 15
        while not re.search(rf"@{name} +\w+ +waiting", self.b("status")):
            self.assertLess(time.time(), end, f"@{name} never went to sleep")
            time.sleep(0.1)
        return p

    def two_workers(self):
        self.b("add", "aa", "x", "--owns", "a.py")
        self.b("add", "bb", "x", "--owns", "b.py")
        self.b("add", "judge", "x", "--role", "verifier")
        self.b("join", "--as", "aa")
        self.b("join", "--as", "bb")
        self.write("b.py", "bb")

    def test_overwriting_a_sleeping_members_file_is_reported(self):
        self.two_workers()
        self.b("post", "--as", "bb", "@judge ready")
        waiting = self.asleep("bb")
        self.write("b.py", "aa was here")
        self.b("join", "--as", "judge")
        self.b("verdict", "pass", "--problems", "none", "--as", "judge", "--on", "bb", "looks fine")
        woke = waiting.communicate(timeout=20)[0]
        self.assertIn('b.py changed while @bb was asleep in "wait"', woke)
        self.assertIn("passed, but look at that change first", woke)  # not told to stop yet
        self.b("leave", "--as", "aa", "@lead bye")
        self.b("leave", "--as", "bb", "@lead bye")
        self.b("leave", "--as", "judge", "@lead bye")
        self.assertIn('b.py changed while @bb was asleep in "wait"', self.b("done", "ok"))

    def test_done_looks_at_members_still_asleep(self):
        self.two_workers()
        self.asleep("bb")
        self.write("b.py", "aa was here")
        self.b("leave", "--as", "aa", "@lead bye")
        self.assertIn('b.py changed while @bb was asleep in "wait"', self.b("done", "ok"))

    def test_changes_to_a_stopped_members_files_are_reported_once(self):
        self.two_workers()
        self.b("leave", "--as", "bb", "@lead done")
        self.b("wait", "--as", "lead", "--seconds", "1")
        self.write("b.py", "aa was here")
        out = self.b("wait", "--as", "lead", "--seconds", "1")
        self.assertIn("b.py changed after @bb stopped", out)
        self.assertNotIn("no agent running: @bb", out)  # restarting it is the lead's call
        self.assertNotIn("changed after", self.b("wait", "--as", "lead", "--seconds", "1"))
        self.assertEqual(self.b("show").count("b.py changed after @bb stopped"), 1)

    def test_ending_a_dead_agent_does_not_ask_for_a_new_one(self):
        self.two_workers()
        self.asleep("bb").kill()
        self.write("b.py", "aa was here")
        self.b("ended", "bb")
        out = self.b("wait", "--as", "lead", "--seconds", "1")
        self.assertIn('b.py changed while @bb was asleep in "wait"', out)
        self.assertNotIn("no agent running: @bb", out)

    def test_edits_after_the_run_are_not_reported(self):
        self.two_workers()
        self.b("leave", "--as", "aa", "@lead bye")
        self.b("leave", "--as", "bb", "@lead bye")
        self.b("done", "ok")
        self.write("b.py", "the user's own edit")
        self.assertNotIn("The board can't tell who did it", self.b("status"))

    def test_changes_before_a_member_starts_are_reported_to_it(self):
        self.b("add", "w", "x", "--owns", "src/**")
        self.write("src/new.py", "not from w")
        self.assertIn("src/new.py changed before @w started", self.b("join", "--as", "w"))

    def test_a_deleted_file_counts_as_changed(self):
        self.write("b.py", "x")
        self.b("add", "w", "x", "--owns", "b.py")
        self.b("join", "--as", "w")
        self.b("leave", "--as", "w", "@lead done")
        (self.root / "b.py").unlink()
        self.assertIn("b.py changed after @w stopped", self.b("status"))

    def test_a_verdict_says_if_the_file_changed_behind_its_owner(self):
        self.two_workers()
        self.b("leave", "--as", "bb", "@judge done")
        self.write("b.py", "aa was here")
        self.b("join", "--as", "judge")
        out = self.b("verdict", "pass", "--problems", "none", "--as", "judge", "--on", "bb", "fine")
        self.assertIn("b.py changed after @bb stopped", out)

    def test_a_members_own_edits_are_not_reported(self):
        self.two_workers()
        self.b("wait", "--as", "bb", "--seconds", "1")
        self.write("b.py", "between two waits")
        self.b("wait", "--as", "bb", "--seconds", "1")
        self.write("b.py", "after waking")
        self.b("post", "--as", "bb", "@lead more")
        self.write("b.py", "after posting")
        self.b("ended", "bb")
        self.b("join", "--as", "bb")
        self.write("b.py", "by the next agent")
        self.assertNotIn("The board can't tell who did it", self.b("status"))

    def test_a_cut_off_wait_proves_nothing(self):
        self.two_workers()
        waiting = self.asleep("bb")
        waiting.kill()
        waiting.communicate()
        db = sqlite3.connect(self.root / ".swarm/job/board.db")
        with db:
            db.execute("UPDATE members SET heard = heard - 60 WHERE name = 'bb'")
        db.close()
        self.write("b.py", "perhaps bb itself")
        self.assertNotIn("The board can't tell who did it", self.b("status"))
        self.b("wait", "--as", "bb", "--seconds", "1")
        self.assertNotIn("The board can't tell who did it", self.b("status"))

    def test_reassigned_files_belong_to_their_new_owner(self):
        self.two_workers()
        self.b("leave", "--as", "bb", "@lead done")
        self.b("claim", "bb", "--owns", "c.py")
        self.b("claim", "aa", "--owns", "a.py,b.py")
        self.write("b.py", "aa owns it now")
        self.assertNotIn("The board can't tell who did it", self.b("status"))

    def test_known_limit_an_overwrite_while_the_owner_is_working_is_not_seen(self):
        # Contents can't say who wrote them. Both are busy, so this could be bb's own edit.
        self.two_workers()
        self.write("b.py", "aa was here")
        self.b("post", "--as", "bb", "@lead done")
        self.b("leave", "--as", "aa", "@lead bye")
        self.b("leave", "--as", "bb", "@lead bye")
        self.assertNotIn("The board can't tell who did it", self.b("done", "ok"))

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

    def test_the_verifier_gets_the_users_request(self):
        self.b("add", "w", "my shorter version", "--owns", "a.py")
        self.b("add", "judge", "check it", "--role", "verifier")
        joined = self.b("join", "--as", "judge")
        self.assertIn("The user's request, as @lead put it on the board:\nDo the thing", joined)
        self.assertIn("Check against the user's request", joined)

    def test_a_goodbye_does_not_need_a_new_agent(self):
        self.two_workers()
        self.assertIn("Only for a member", self.b("skip", "bb", ok=False))  # still running
        self.b("leave", "--as", "bb", "@lead done")
        self.assertIn("nothing unread", self.b("skip", "bb", ok=False))
        self.b("post", "--as", "aa", "@bb thanks, all good")
        self.assertIn("run: skip bb", self.b("wait", "--as", "lead", "--seconds", "1"))
        self.b("leave", "--as", "aa", "@lead bye")
        self.assertIn("run: skip bb", self.b("done", "ok", ok=False))
        self.assertIn("Skipped #", self.b("skip", "bb"))
        self.assertIn("Skipped for @bb", self.b("show"))
        self.assertIn("Finished", self.b("done", "ok"))

    def test_a_failed_check_cannot_be_skipped(self):
        self.two_workers()
        self.b("leave", "--as", "bb", "@lead done")
        self.b("leave", "--as", "aa", "@lead done")
        self.b("join", "--as", "judge")
        self.b("verdict", "fail", "--as", "judge", "--on", "bb", "prints the wrong thing")
        self.b("post", "--as", "judge", "@bb thanks")
        self.assertNotIn("skip bb", self.b("wait", "--as", "lead", "--seconds", "1"))
        self.assertIn("Not skipped", self.b("skip", "bb", ok=False))
        self.assertIn("prints the wrong thing", self.b("join", "--as", "bb"))  # still there for the new agent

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

    def test_a_dropped_worker_cannot_claim(self):
        self.b("add", "w", "x", "--owns", "a.py")
        self.b("drop", "w")
        self.b("add", "w2", "x", "--owns", "a.py")
        self.assertIn("was dropped", self.b("claim", "w", "--owns", "a.py", ok=False))
        self.assertIn("was dropped", self.b("claim", "w", "--owns", "b.py", ok=False))

    def test_control_codes_are_removed_everywhere(self):
        self.call(SCRIPT, "new", "codes", "--goal", "the \x1b[2Jgoal", "--project", str(self.root))
        copy = self.root / ".swarm/codes/board.py"
        self.call(copy, "add", "w", "--file", "-", stdin="the \x1b]0;x\x07brief")
        shown = self.call(copy, "join", "--as", "w")
        self.call(copy, "post", "--as", "w", "--file", "-", stdin="@lead a \x1b[31mred\x9b post")
        shown += self.call(copy, "wait", "--as", "lead", "--seconds", "3") + self.call(copy, "status") + self.call(copy, "show")
        for text in ("the [2Jgoal", "the ]0;xbrief", "a [31mred post"):
            self.assertIn(text, shown)
        self.assertNotRegex(shown, r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")

    def test_many_at_once(self):
        for i in range(6):
            self.b("add", f"w{i}", "x")
        with ThreadPoolExecutor(12) as pool:
            list(pool.map(lambda n: self.b("post", "--as", f"w{n % 6}", f"note {n}"), range(36)))
        numbers = [int(n) for n in re.findall(r"^#(\d+) ", self.b("show"), re.M)]
        self.assertEqual(numbers, list(range(1, 43)))  # 6 briefs, 36 posts, none lost


if __name__ == "__main__":
    unittest.main()
