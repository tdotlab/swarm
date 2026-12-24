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

## Anything else

Any tool that starts sub-agents which can run commands at the same time should do.
If they can only run one after another, it still works but saves no time: tell the
user. Codex has not been tried.
