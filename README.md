# Swarm

`/swarm` for Claude Code, Hermes and Muse. Your agent splits a job between several
sub-agents that work at the same time and talk on one shared message board, with a
verifier checking the work.

It is modelled on the public description of Google Antigravity's
[`/swarm`](https://antigravity.google/docs/swarm), written from scratch. For long
projects that need a brief and milestones, use [Teamwork](https://github.com/tdotlab/teamwork).

    /swarm Add input validation to the users, orders and products handlers, with tests

It has two parts:

- **The skill**, `skills/swarm/SKILL.md`: how the lead runs a swarm.
- **The board**, `skills/swarm/scripts/board.py`: one Python file, no dependencies. It
  carries the posts, wakes whoever is named, refuses two members the same file, tells
  the lead when someone needs starting or everyone has stalled, and notices when files
  change after they were checked.

Members sleep in a waiting command, which uses no tokens. A run lives in
`.swarm/<name>/` in your project. Watch one with
`python .swarm/<name>/board.py show --follow`.

It needs Python 3.9 or later, and uses many more tokens than one agent.

## Install

Put `skills/swarm` where your agent looks for skills:

- **Claude Code:** `~/.claude/skills/swarm`
- **Hermes:** add its full path to `skills.external_dirs` in the config
- **Muse:** ask it to add the folder as a custom skill

## Test

    python -m unittest discover tests

What has been tried so far is in [docs/STATUS.md](docs/STATUS.md).
