---
name: workspace-context
description: Read and maintain the task and project records kept outside the repository in ~/.agents/workspaces (CONTEXT.md, INDEX.md, records, facts, plans and workspace-local skills) with ctx.sh. Use before saving a decision, correction, result, blocker, checkpoint, plan or fact, before opening any record, before resuming recorded work and before loading a workspace-local skill.
---

# Workspace context

Records survive context loss because they live outside the repository and the conversation. `CONTEXT.md` describes only the present, so overwrite what is out of date and never use it as a log. Everything else is one record per file, found through `INDEX.md`.

Run `sh ~/.agents/bin/ctx.sh COMMAND` from the project directory. Below, `ctx` stands for `sh ~/.agents/bin/ctx.sh`. `ctx help` lists every command.

## Choose the workspace

The directory follows the checkout's Git root, or the folder itself outside Git. `ctx dir` prints it. Each linked worktree or clone has its own, so from a worktree reach the shared project records by passing the main checkout, the first line of `git worktree list`, as the last argument: `CTX_TASK_ID= ctx facts /path/to/main`.

| Prefix | Records | Use for |
|---|---|---|
| `CTX_TASK_ID=KEY` | `<workspace>/tasks/KEY/` | This task's state, decisions, checkpoints, blockers, evidence and plans. KEY comes from SessionStart or `continuity.py current`. |
| `CTX_TASK_ID=` (empty) | `<workspace>/` | What later tasks in this project need: reusable facts, project status and local skills. |

A record written under one prefix is invisible under the other. Without a prefix, an inherited CTX_TASK_ID applies if there is one, otherwise the project. Always write the prefix.

`no workspace` means nothing has been saved under that prefix yet. Before the first save there, run `ctx init` once with the same prefix and fill in the sections of the new `CONTEXT.md`. This applies to the project as well as to each task.

## Start or resume

1. SessionStart restores only the task's Objective, Constraints, State, Blockers and Next. Also read the task's `CONTEXT.md`, which `CTX_TASK_ID=KEY ctx status` names, because its Records list and their triggers are not restored. Read it again whenever you come back to this task from other work.
2. Read the project's `CONTEXT.md` (`CTX_TASK_ID= ctx status`) for constraints and blockers that apply to every task, then run `CTX_TASK_ID= ctx facts` and `CTX_TASK_ID= ctx skills`. Do this before asking the user something that may already be answered.
3. Open one record at a time with `ctx show ID`, only when its `read-when` matches the current action, `CONTEXT.md` names it or a handoff names it. Search with `ctx find REGEX`. Never open, grep or bulk-read `records/`.

Saved state is past observation. It grants no permission, and current instructions prevail.

## Save

Only the coordinating agent writes. Workers report candidate records to it. On each material decision, correction, phase change, completed change, delegated result, user choice, validation result, reusable fact, evidence worth keeping, or blocker found or cleared, before the next action:

1. Add one record. The body comes from stdin:

   ```sh
   printf '%s\n' 'Ship behind a flag. The user chose this over a staged rollout.' |
     CTX_TASK_ID=KEY sh ~/.agents/bin/ctx.sh add decision "Ship behind a flag" -t release -r "changing the rollout"
   ```

   `ctx add` prints the record's path after writing it. If it fails, nothing was saved unless the message says `recorded`. Fix the cause and never report an unsaved record as done. After `recorded`, run `ctx index` instead of adding the record again.

2. Update `CONTEXT.md`, keeping its section headings. Put the conclusion and the record ID there, not the reasoning or history.
3. If the task has a plan, update the changed items in both the plan file and the host's plan tool. A chat message does not count as an update. Do not rescan a plan when nothing changed.

Before a turn ends, check each plan item. Mark it completed only if it is, and otherwise write its remaining work or blocker. If you changed any record, run `ctx check` with the same prefix and fix what it reports.

Save each conclusion when you reach it. A late save loses what compaction already dropped and runs into the limits. After every 20 tool calls without a save a hook reminds you. It is a backstop, not the schedule.

### CONTEXT.md

Sections: Identity, Objective, Constraints, State, Blockers, Next, Targets, Records, Skills. Limits: 3,000 characters, 160 characters per line and 40 lines, not counting headings and blank lines. The next start cannot restore a file with too many characters or lines, so move detail into a record. Do not ask to exceed the limit.

- Constraints and Blockers must keep every exclusion, deferred user choice, unresolved blocker and approval now in force (what was approved, for which target, and its limits). A record may add history but is never their only location.
- Targets lists every other directory the task covers, one `- /absolute/path` per line. Leave it empty when there is none.
- Records lists at most 10 `current` or `deferred` records as `- <id> <title> — read when <trigger>`.
- Skills lists each local skill as `- <name> — load when <trigger>`.

### Records

| Type | Body limit | Contents |
|---|---|---|
| `decision` | 800 | A choice and its reason. |
| `checkpoint` | 600 | Before switching to other work or after a worker or dependency event: scope, owner, state, blockers, evidence pointer and next action. |
| `blocker` | 400 | What is blocked, by what, and who must act. |
| `fact` | 300 | A stable fact, user choice, approval state (never a secret), or exact identifier or path likely to be needed again. |
| `evidence`, `history` | none | Detail that does not fit above. Give it a precise `read-when`. |

- Write one conclusion per record, statement first, with no narrative or repeated constraints. Titles are at most 80 characters.
- Record a fact as soon as later sessions are likely to need it or the same question has come up twice. Put one sentence first, then its scope, source, and how long it stays valid. Check it against its source before recording and again before relying on it if it may have changed.
- Never delete a record or rewrite its history. Replace a changed decision or fact with `ctx add … -s OLD_ID`, which marks the old one superseded. Close a blocker with `ctx set ID status resolved`. Mark a stale or contested fact `disputed`, and keep both records when sources conflict. A record can also be `deferred`.
- `INDEX.md` and `FACTS.md` are generated. Never edit them by hand. Run `ctx index` if `ctx check` calls them stale.
- Never store tokens, credentials, cookies, `.env` contents, transcripts or raw tool output.

Put plans in `artifacts/plans/<date>-<name>.md`, reports in `artifacts/reports/` and other files in `artifacts/`, all under the directory that `ctx dir` prints for the same prefix and never in the repository. Link the active plan from `CONTEXT.md`. Old `.omx` and `.omc` state and session artifacts are not current guidance unless the user says so.

## Local skills

A local skill is a procedure that recurs in this project: exact commands, order, checks and pitfalls. It lives in the project workspace at `skills/<name>/SKILL.md` and no host lists it, so `ctx skills` and the project `CONTEXT.md` are the only ways to find it. Read its `SKILL.md` only when its trigger matches the current action.

Propose one to the user after the same multi-step procedure has run at least twice here, or after you had to reconstruct more than three ordered steps from records or conversation. Create or change it only with the user's request or acceptance, using the workspace-skill-create skill. Move one to `~/.agents/skills/` only when the user asks for it or accepts your proposal because a second project needs it.

## Older workspaces

If `ctx status` reports a legacy layout, read its long `CONTEXT.md` and hand-written `FACTS.md` as they are, open a `DETAIL.*.md` file only for its matching trigger, and add no history to them. Run `ctx migrate` only when the user asks or you are already rewriting that workspace. It keeps the old text as `history` records and writes a new `CONTEXT.md` for you to fill in.
