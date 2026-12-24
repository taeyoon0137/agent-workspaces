---
name: workspace-skill-create
description: Create, update or remove a workspace-local skill, a procedure stored in ~/.agents/workspaces/<id>/skills/ for one project only. Use when the user asks to save, change or remove a repeated procedure for this project or accepts a proposal to do so. Not for global skills, skills inside a repository or ordinary work.
---

# Create a workspace-local skill

A local skill records a procedure that recurs in one project so later sessions follow it instead of working it out again. No other project and no host skill list shows it. Sessions find it through the project's `CONTEXT.md` and `ctx skills`, so always list it there.

Local skills belong to the project, not to one task. Use an empty key, `CTX_TASK_ID=`, on every command here. Below, `ctx` stands for `sh ~/.agents/bin/ctx.sh`.

## Before creating one

- Create it only after the user asks for it or accepts your proposal. In a proposal, name the procedure, show that it recurred (record IDs or the steps just run) and state its trigger. Then wait for the answer.
- Do not create one for one-off work, for anything a global skill or the repository's instructions already cover, or for state that belongs in a record.

## Create

1. Run `CTX_TASK_ID= ctx init`. It prints the project's directory and leaves existing files alone.
2. Write `skills/<name>/SKILL.md` in that directory. Use lowercase letters, digits and hyphens for the name.

   ```markdown
   ---
   name: <same as the folder>
   description: <one sentence: what it does and "Use when …">
   ---

   # <Title>

   <one line: the goal and the state it assumes>

   ## Steps
   1. <exact command or action> → verify: <observable check>

   ## Pitfalls
   - <known failure and its fix>
   ```

3. In the project `CONTEXT.md`, add `- <name> — load when <trigger>` under `## Skills`, within the file's limits.
4. Record why it exists:

   ```sh
   printf '%s\n' '<why this procedure needs a skill>' |
     CTX_TASK_ID= sh ~/.agents/bin/ctx.sh add decision "Local skill <name> created" -t skill
   ```

5. Run `CTX_TASK_ID= ctx check` and fix what it reports.

Aim for under 2,000 characters. Split a skill that would pass 4,000. Leave out narrative, shared policy and secrets. Name the environment variable or where a secret is kept instead of its value.

## Update or remove

Do either only when the user asks for it or accepts your proposal.

- Update: edit the file in place and add a one-line `checkpoint` record that says what changed.
- Remove: delete the folder and its `## Skills` line, and add a `decision` record.

Do not copy a local skill into the repository, `~/.agents/skills/` or another workspace. That is a separate decision for the user.
