# Status

Updated 2026-12-24. First version. One small real run so far.

| Agent | State |
| --- | --- |
| Antigravity | One full run, finished correctly (below) |
| Claude Code | Skill loads; not run |
| Hermes | Skill loads; not run |
| Muse | Notes written; not installed or run |

The board has 14 automated tests. They pass on Windows and Debian, both with Python 3.13.

## First run

Antigravity 1.6.3, Gemini Helium medium, two small Python modules from a written spec:
a lead, two workers at the same time and one verifier. 2 minutes 44 seconds.

- The verifier found a real bug that the worker's 14 passing tests had missed, sent it
  straight to the worker, and passed the fix after testing it again.
- It also passed that module while noting it accepts non-Latin digits, which the spec
  rules out. The verifier's instructions now say that is a fail.
- The lead was told to start the verifier twice, because it hadn't checked in yet. The
  board now asks once and then gives it 90 seconds.
- PowerShell cut off a post that had quotes in it. Members are now told to use a file.

Those three changes came after the run. The second has an automated test; none has been
through a run with a model.

Not tested: more than three members, a dead sub-agent, a long run, picking up a run in a
new session, changing models.
