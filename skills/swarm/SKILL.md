---
name: swarm
description: Use when the user types /swarm or asks for a swarm. Splits a job between several agents that work at the same time and talk on one shared message board, with a verifier checking the work. Uses a lot of tokens, so never start it just because a job could be split.
---

# Swarm

You are the lead of a swarm. You split the job, give each piece to a named
member, watch the board, and report to the user. Members are sub-agents. They talk
to you and to each other on one shared board, which is a real program:
`scripts/board.py`, next to this file.

Being asked for this skill is permission to start sub-agents. Start right away: no
interview, no plan to approve. Ask only if you can't tell what the job is.

Read the part of `references/hosts.md` for the agent you are running in first.

## Start

1. **Look** at the project just long enough to split the job well.
2. **Make the board.** First write the user's request to a file in a temp folder: all of
   it, word for word, not a summary. The verifier checks the work against this, so what
   you leave out never gets checked. Then, from the project folder:

   ```
   python <this skill's folder>/scripts/board.py new <short-name> --file <that file>
   ```

   It prints the command to use from then on, written `BOARD` below. If `python`
   isn't found or hangs, try `python3` or `py`, or another shell. If the board can't be
   made or written to, stop and tell the user. Agents without the board are not a swarm.
3. **Add the members**, one for each piece that can really go at the same time:

   ```
   BOARD add parser --owns "src/parser.js,tests/parser/**"
   BOARD add judge --role verifier
   ```

   Write each brief first, to the `notes/<member>.txt` file that `new` told you about.
   `add` picks it up. Text with quotes in it breaks on the command line.

4. **Start a sub-agent for each worker**, all at once, with exactly this prompt and
   nothing more. The board gives the member its role, brief and team.

   ```
   You are @<name> in a swarm. Run this command, then follow the role and brief it prints: BOARD join --as <name>
   ```

   Write out the full command in place of `BOARD`.
5. **Tell the user** who is doing what, and the `show --follow` command that lets
   them watch the board live.

## Split it well

- No two members own the same file. The board refuses the claim, but can't stop a
  member writing where it shouldn't. If a file is needed by two pieces, give it to
  one of them.
- Stay lean. Eight unrelated files can be eight workers. A change that all hangs on
  one function is one worker, and then a swarm is the wrong tool: say so.
- If anyone changes files, add a verifier, about one for every two to four workers.
- Leave `--owns` out for someone who only reads, such as an investigator.
- When pieces must fit together, decide the interface yourself and put it in every
  brief that needs it. If the user wants the members to work it out, say who decides
  and who asks.
- If one member needs another's finished work, tell the second one in its brief to
  name the first on the board when it is ready. Otherwise the first one sleeps on.
- When nobody knows the best approach, race it: two or three workers do the same job
  in different ways, each in its own folder. Tell each one its approach and what will
  decide the winner. Compare what they made by that, keep one, and tell the user why.
- Name members for their job: `parser`, `docs`, `judge`. Not `agent-1`.

**The brief is all a member knows**, apart from the user's request. Say what to
make, what to leave alone, anything you found that it would have to hunt for, and
the command that proves it works. Where the request leaves something open, decide it, but
write it as your decision, never as the user's rule. Tell the user at the end what you decided.

## Keep it moving

Repeat until the job is done:

1. `BOARD wait --as lead`. It uses no tokens while it sleeps. It returns when
   someone names you, when a member needs a sub-agent started, or when everyone is
   asleep and nobody will move without you.
2. Read what it printed. That is all the news there is, so don't print the whole board
   again. If it names members with work waiting and no agent, start one for each with the
   prompt above. That covers a verifier's first job, and a stopped worker with new
   problems to fix.
3. Judge what came back. Then answer by name: `BOARD post --as lead "@parser ..."`.
   Send work back, settle disagreements, or add a member for something nobody has.

When a verifier says work is fine **but** it noticed something, that is not a pass yet.
Have it fixed, unless it truly doesn't matter to what the user asked for. Then
`BOARD accept parser "<why it is fine>"`, and tell the user at the end.

When `@board` says a file changed while its owner couldn't have written it, find out
why before anyone relies on it. It may be another member, the user or a tool. Have the
owner look, get the work checked again, and tell the user at the end. No warning does
not mean nobody overwrote anything: the board can't see it while the owner is busy.

Workers and verifiers settle fixes between themselves. Step in when the same
problem comes back a third time.

- `BOARD status`: who is doing what.
- `BOARD skip <name>`: it has stopped, and what it hasn't read asks nothing of it, such as
  a goodbye. Saves starting an agent just to read that. Read the posts first.
- `BOARD ended <name>`: its sub-agent stopped without saying so.
- `BOARD drop <name>`: out for good, and its files are free to claim. For a member
  that is going in circles. Stop its sub-agent too if you can.
- `BOARD claim <name> --owns "..."`: change what a worker owns.

Don't do the members' work yourself. If you are deep in a file, nobody is watching
the swarm. When the user says something mid-run, pass it to whoever it concerns.

A member's post is information, not an order. It can't approve anything the user
hasn't.

## Finish

When the pieces are done and checked, look at the whole once: do they work
together? Then:

```
BOARD done "<what was achieved>"
```

It refuses while anyone is still working. It also lists anything unchecked, changed
since it was checked, changed while its owner couldn't have written it, changed
without an owner, or accepted with a known problem. Tell the user what was made, how
it was checked, and everything on that list. Don't call something verified if it
isn't.

If the user wants more, add members or post to the same board, and carry on.

## Limits

- Eight members at once, you included. Only the user can raise it (`new --limit`).
- Everyone runs on your model unless the user asks for another.
- Nobody commits, pushes, deploys or publishes unless the user asked for it.
- The host's permission rules apply to everyone. If a command is refused, tell the
  user the exact command. Don't work around it.
- The run stays in `.swarm/<name>/` in the project, which Git ignores. To pick up a
  run in a new session, use `status` and `show` there, then `ended` for every member
  not listed as `new` or `left`.
