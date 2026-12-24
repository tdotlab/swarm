# Host notes

Tool names change. If they differ from these, trust the tools you have.

On every host, a member's `wait` has to hold that member until it returns. It gives
up after 110 seconds, under the usual command limits. If your host moves long
commands to the background and lets the agent carry on, the board's warnings about
files changed during a `wait` can be wrong.

## Claude Code

- Start members with the `Agent` tool, `general-purpose`, in the background, all in
  one message. Don't use `Explore`: it may not be able to run the board.
- Run `BOARD wait --as lead --seconds 1800` as a background command. You are woken
  when it returns, so end your turn and the user can keep talking to you. Then read
  that command's output file: the posts are in it.
- **Models:** the `Agent` tool's `model` and `effort`, if the user asks.
- On Windows, `python` can hang in the Bash tool. Use the PowerShell tool for `new`.
  After that, use the exact command it prints.

## Hermes

- Start members with `delegate_task`, `tasks=[{goal, context}, ...]`. Put the prompt
  in `goal`, unchanged.
- **In a chat** it returns at once. Run `BOARD wait --as lead --seconds 1800` as a
  background terminal command with `notify_on_complete`, then end your turn.
- **In a one-shot or cron run** it blocks until the members finish, so you can't act
  in between. Put the verifier in the same batch as the workers. A one-shot run may
  start only two sub-agents in total (`delegation.oneshot_max_children`), so tell the
  user a swarm belongs in a chat.
- At most 10 at once by default (`delegation.max_concurrent_children`). One level of sub-agents is enough.
- **Models:** `run_provider`, `run_model` and `run_effort` on each task, if you have
  them (the `any-model` plugin) and the user asks. Otherwise there is no choice.
- Members can't ask the user to approve a command, so a risky one is refused, or
  approved without asking if `delegation.subagent_auto_approve` is on.

- Hermes may rewrite installed skills by itself after a run. Install this one as a copy,
  not a link to a Git folder.

## Muse

- Start members with `subagent.spawn`, the prompt in `message`. It returns at once.
- Then run `BOARD wait --as lead` yourself, again and again, until the job is done.
- Members can see your whole conversation. Keep your opinion of the work out of it until
  the verifier has given its own.
- If a safety check stops you acting on something the board printed, ask the user.
- **Models:** can't be set.
- They share a small VM. Use two or three workers.
- Keep the project in the persistent workspace, not a temp folder.

## Antigravity

It has its own `/swarm`, so use that. This one works there for testing: start members
with its sub-agent tool, then run `BOARD wait --as lead` yourself, again and again.

## OpenCode

Works like Antigravity: start members with its sub-agent tool, then run
`BOARD wait --as lead` yourself, again and again.

## OpenClaw

- Start members with `sessions_spawn`, the prompt in `task`, plus this line: "Run every
  `wait` with `awaitResults: true`." Without it, OpenClaw returns after ten seconds
  while the `wait` is still running, and the member thinks it is over.
- Leave `visible` off. Set `cwd` to the project folder.
- Run `BOARD wait --as lead --seconds 1500` as an ordinary command. OpenClaw moves it to
  the background and wakes you when it ends, so end your turn with `sessions_yield`.
- Five members at once by default (`agents.defaults.subagents.maxChildrenPerAgent`).
- **Models:** `model` and `thinking`, if the user asks.
- OpenClaw has a "swarm" setting of its own. It collects answers from many agents, but
  they can't talk to each other. This skill doesn't use it.

## Codex

- Start members with `spawn_agent`, the prompt as its message. If it has `fork_turns`,
  pass `"none"`; if it has `fork_context`, leave it off. Members only need the prompt.
- Then run `BOARD wait --as lead` yourself, again and again, until the job is done.
- The sandbox must let you write in the project folder. If `new` is refused, tell the
  user; don't go on without the board.
- Three sub-agents at once may be the limit. If a start is refused for that, use fewer.
- On Windows, folders that Python's `tempfile` makes inside the sandbox can't be opened or
  deleted afterwards. If a worker needs temporary files, put this in its brief: "Make
  temporary folders with `os.mkdir` inside the project, not `tempfile`, and delete them."

## Anything else

Any tool that starts sub-agents which can run commands at the same time should do.
If they can only run one after another, it still works but saves no time: tell the
user.
