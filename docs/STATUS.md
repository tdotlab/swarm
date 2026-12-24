# Status

Updated 2026-12-24. Small jobs work on four agents. Nothing big has been tried.
No model has run the board since it began warning about changed files.

| Agent | State |
| --- | --- |
| Claude Code | One full run, Haiku 5.5 |
| Muse | One full run; needed the user's OK once (below) |
| OpenCode 2.1.2 | Two full runs, Muse Ember 1.1 (free) |
| Antigravity 1.6.3 | One full run, Gemini Helium medium |
| Hermes | Skill loads; not run |
| Codex | Not tried |

The board has 30 automated tests. They pass on Windows (Python 3.13) and Linux (Python 3.9).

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

## Changed since the runs

One worker could overwrite another's file and `done` still said every changed file
belonged to someone. The board now records a worker's files while it can't be writing
them and warns about any difference. Checked without models: the tests, and a
scripted run with real file changes in which the old board told the owner its work
had passed and the new one reported the overwrite. It can't see changes made while
the owner is busy; see the README.

## What the runs changed

- Three verifiers on three models passed work while mentioning a fault. A pass now has to say whether
  there were problems, and one with problems waits for the lead to accept it. **No model has reached
  this yet:** the verifier given the `inf` bug found it, then ran out of free usage before its verdict.
- Muse's safety check stopped the lead acting on board output that told it to start an agent. The
  board now only reports who has work waiting. Not run on Muse since.
- Members on Muse can see the lead's conversation: one knew a code word said only there.
- Long text goes in files, because PowerShell breaks quotes.

## Not tested

More than four workers, a race, a long run, replacing a dead member with a real model, picking up a
run in a new session, changing models, and what a model does with a changed-file warning.
