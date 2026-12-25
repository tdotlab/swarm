# Status

Updated 2026-12-24. Small jobs work on seven agents. Nothing big has been tried.

| Agent | State |
| --- | --- |
| Claude Code | One full run, Haiku 5.5 |
| Muse | One full run; needed the user's OK once (below) |
| OpenCode | Two full runs on 2.1.2, Muse Ember 1.1 (free); one on 2.6.7, DeepSeek V4.1 Flash |
| Antigravity 1.6.3 | One full run, Gemini Helium medium |
| Hermes 0.23.6, Windows | One full run, DeepSeek V4.1 Flash |
| Hermes 1.0.7, Linux | One full run, Solar Mini 4.5 (free) |
| Codex terminal 0.173.0-alpha | One full run, DeepSeek V4.1 Flash |
| OpenClaw 2026.12.20 | Two full runs, DeepSeek V4.1 Flash |

The board has 34 automated tests. They pass on Linux (Python 3.12). The earlier 33 passed on Windows (Python 3.14), and the first 30 also passed on Linux (Python 3.9).

`npx skills add` installed all three files for Claude Code, Codex, OpenCode and
Antigravity from a local copy of the repo. From GitHub, it was checked for Claude Code.

## Runs, all on 2026-12-24

Each had two to four workers and one verifier, and took two to four minutes.

- **Antigravity, two modules.** The verifier found a real bug, sent it to the worker and passed the fix.
- **Claude Code, unit converter.** Good result, but the verifier passed a wrong answer (`inf cm`) with
  a note. One worker was never told that the file it was waiting for was ready.
- **Muse, pack and unpack.** One worker asked the other for the file format on the board, slept, woke
  on the answer and built from it.
- **OpenCode, bill splitter.** A worker found and fixed the bug planted in its file.
- **OpenCode, Roman numerals and number words.** The only full run on the current wording. No faults
  found by the verifier or by a separate exhaustive check.

## Second round, 2026-12-24

The same job on Hermes, Codex, OpenClaw and OpenCode 2.6.7: two small modules, one worker for
each and one verifier. Every run finished, and the tests passed when rerun by hand. A separate
checker compared the results with its own version of both functions.

- **Three of the first four leads shortened the user's request on the board.** On OpenClaw the lead
  also added a rule of its own, called it the user's, and the verifier passed work against it. The
  board now asks for the request word for word, the verifier checks against that instead of only
  the brief, and the lead marks its own decisions as its own.
- **With that wording, all three later runs** (OpenClaw, OpenCode, Hermes on Linux) put the whole
  request on the board. On Linux the lead listed for the user what it had decided where the request
  was open.
- A worker's last "signing off" post could stop the lead from finishing, because nobody was left to
  read it. `skip` now settles such posts, but never a failed check.
- On Codex, a first try with a read-only sandbox couldn't make the board, and the lead carried on
  without one. It is now told to stop.
- The OpenCode verifier found a real edge case (the Kelvin sign turning into a `k`), and the worker
  fixed it.

## Changed after the first round
One worker could overwrite another's file and `done` still said every changed file
belonged to someone. The board now records a worker's files while it can't be writing
them and warns about any difference. Checked without models: the tests, and a
scripted run with real file changes in which the old board told the owner its work
had passed and the new one reported the overwrite. It can't see changes made while
the owner is busy; see the README.

## What the runs changed

- Three verifiers on three models passed work while mentioning a fault. A pass now has to say whether
  there were problems, and one with problems waits for the lead to accept it. **No model
  reached this in the first round:** the verifier given the `inf` bug found it, then ran out of free usage before its verdict.
- Muse's safety check stopped the lead acting on board output that told it to start an agent. The
  board now only reports who has work waiting. Not run on Muse since.
- Members on Muse can see the lead's conversation: one knew a code word said only there.
- Long text goes in files, because PowerShell breaks quotes.

## Not tested

More than four workers, a race, a long run, replacing a dead member with a real model, picking up a
run in a new session, changing models, and what a model does with a changed-file warning.
