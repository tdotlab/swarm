# Swarm

- `skills/swarm/SKILL.md` is the process and stays free of host-specific tool names.
  Those go in `references/hosts.md`.
- `skills/swarm/scripts/board.py` is the board. One file, standard library only,
  Python 3.9+, Windows and Linux. `new` copies it into each run, so it must work alone.
- It is modelled on Antigravity's `/swarm`: starts at once, one open board, everyone
  sees everything. Teamwork's ideas (briefs to approve, milestones, hidden reports)
  belong in Teamwork.
- Never paste in text from Antigravity's built-in skills. Work from its public docs.
- The text the board prints is what steers the members. Keep it short: it is paid for
  on every run.
- Run `python -m unittest discover tests` after changing the board. Update
  `docs/STATUS.md` with what was really run, on which agent and model.
