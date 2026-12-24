# Swarm

A skill for jobs that split into pieces. Your agent gives each piece to a sub-agent,
runs them at the same time, and puts them all on one shared message board, with a
verifier checking the work.

The rule that carries it: the board only says what it can show. It refuses two
members the same file, drops a pass when the files change, and says when a file
changed while its owner couldn't have been writing it. It doesn't know who wrote
anything.

It follows the public description of Google Antigravity's
[`/swarm`](https://antigravity.google/docs/swarm), written from scratch to run
inside other agents. Each run stays within one agent. For long projects that need a
brief and milestones, use [Teamwork](https://github.com/tdotlab/teamwork).

It has two parts:

- **The skill**, in [`skills/swarm/SKILL.md`](skills/swarm/SKILL.md): how the lead
  runs a swarm. Plain Markdown.
- **The board**, in [`skills/swarm/scripts/board.py`](skills/swarm/scripts/board.py):
  one Python file, no dependencies. It carries the posts, wakes whoever is named,
  tells the lead when someone needs starting or everyone has stalled, and keeps track
  of who owns what and what has been checked.

It needs Python 3.9 or later, and an agent that can run several sub-agents at once.

## Install

Claude Code, Codex, OpenCode and [others](https://github.com/vercel-labs/skills):

```sh
npx skills add tdotlab/swarm -g
```

Hermes: clone [the repo](https://github.com/tdotlab/swarm) and add the full path of
its `skills` folder to `skills.external_dirs` in `~/.hermes/config.yaml`. Then start
a new session.

Muse: give it a link to the `skills/swarm` folder and ask it to add it as a custom
skill. This way of installing hasn't been tried.

Antigravity has its own `/swarm`. Use that one.

## Use

    /swarm Add input validation to the users, orders and products handlers, with tests

It starts right away, without questions or a plan to approve. Watch the board live
with `python .swarm/<name>/board.py show --follow`. The run stays in `.swarm/<name>/`
inside your project, so a new session can pick it up.

It uses many more tokens than one agent. Members sleep in a waiting command, which
uses none while it sleeps.

## Where it works

| Agent | Tried | Differences and limits |
| --- | --- | --- |
| Claude Code | One full run | You can keep talking to the lead while it waits |
| OpenCode 2 | Three full runs | The lead has to sit and wait |
| Muse | One full run | One model for everyone. Its safety check once stopped the lead; the board was reworded and not run there since |
| Antigravity | One full run | It has its own `/swarm`, so this one is only for testing |
| Hermes | Two full runs, Windows and Linux | In one-shot and cron runs the lead can't steer until members finish, and only two sub-agents may start. Hermes may rewrite installed skills by itself, so give it a copy |
| Codex | One full run, in the terminal | The sandbox must allow writing in the project |
| OpenClaw | Two full runs | Its command tool needs `awaitResults` for the members' waiting command |

All runs were small: two to four workers and a verifier. Details are in
[docs/STATUS.md](docs/STATUS.md), and what to do on each agent is in
[the host notes](skills/swarm/references/hosts.md).

## What the board can't see

File ownership is checked, not enforced. Nothing stops a member writing to a file
it doesn't own.

The board notices such a change only if the file's owner was not writing at the
time: before it started, while it slept in `wait`, or after it stopped. The warning
says which, and `done` lists it again. It goes to the lead, and to the owner if it
is still there.

It misses a change made while the owner is busy, which includes the short moments
between two waits. The owner's own edits and someone else's look the same. A change
that is put back before the board looks is missed too, and so is anything changed
during a `wait` that the agent's command limit cut off.

A warning is not proof that another member did it. It could be you, the lead, a
formatter, or a command the owner left running. It also assumes `wait` really holds
the member: an agent that moves it to the background and keeps editing would set off
a false one.

## Test

    python -m unittest discover tests

No models and no network. They cover the board, not how well any model follows the
skill.
