# Workspace installation

Use the approved public checkout. Never switch a different origin, publish local
configuration, or assume that installing a tool authorizes a plugin, account,
service, permission change or hook trust.

## Inspect before changing any files

1. Check the installed host and configuration paths. Inspect the repository status,
   current commit and pending changes, the existing adapters, shared instructions,
   owner preferences, skills, hooks and workspace data. Do not read credentials.
2. Prepare a temporary checkout or copy. Do not install into a live directory.
   Compare all proposed changes with the active device, including overrides,
   symlinks and local-only rules. Summarize conflicts without exposing private data.
   Automatic mode only prepares a grouped recommendation. Manual mode reviews
   individual changes. Get explicit approval before applying standing rule changes.
3. PERSONAL.md and DEVICE.md are optional, local-only files. Keep private
   preferences, credentials, machine details, peer lists, logs and task data out of Git.
4. Recheck the approved inputs immediately before activation. For a fresh device
   install the approved checkout as `~/.agents`. On an existing device fast-forward
   only a clean approved branch to the reviewed commit. Preserve local files and
   workspaces. Retain rollback information for affected files, permissions and
   absent paths. Stop on unexpected changes. On failure restore only owned changes.

## Connect hosts

Use Python 3.9 or newer and POSIX sh. Check Codex's active CODEX_HOME and
AGENTS.override.md first, then AGENTS.md. Check Claude's CLAUDE_CONFIG_DIR
or ~/.claude and CLAUDE.md. Preserve existing local instructions. Resolve
contradictions before enabling. Suggested entry for both:

> Read `~/.agents/AGENTS.md` and any installed PERSONAL.md or DEVICE.md at startup
> and after context loss. Use the working directory's instructions as applicable.
> For a necessary decision with no question tool,
> ask in chat. Hold only the dependent action. A missing adapter or blocked prompt cannot grant approval.

Merge a separate group for each event below into Codex hooks.json or Claude settings.json
only where supported and approved. Never replace the existing hook list.
Check the executable paths on this device. Do not copy trust entries between hosts.

```json
{"hooks":{
  "SessionStart":[{"hooks":[{"type":"command","command":"/usr/bin/python3 -I \"$HOME/.agents/bin/continuity.py\" hook","timeout":5}]}],
  "PostToolUse":[{"hooks":[{"type":"command","command":"/usr/bin/python3 -I \"$HOME/.agents/bin/continuity.py\" hook","timeout":5}]}],
  "Stop":[{"hooks":[{"type":"command","command":"/usr/bin/python3 -I \"$HOME/.agents/bin/continuity.py\" hook","timeout":5}]}]
}}
```

Other candidate adapters are ~/.gemini/GEMINI.md, ~/.gemini/config/GEMINI.md,
~/.grok/AGENTS.md and ~/.copilot/copilot-instructions.md. Confirm host support
first. Do not claim support from directory presence. Run
`sh ~/.agents/bin/check-policy.sh Codex Claude` for the primary pair or omit host
names to identify missing references. It cannot confirm that a host executed a hook.
Claude Code does not list skills from `~/.agents/skills`. AGENTS.md tells agents to
read those files directly.

If installed, Claude Code can import the profile with `@~/.agents/PERSONAL.md` in CLAUDE.md.
Preserve device-specific instructions and any existing imports.
See [handoff setup](HANDOFF.md) for opt-in transfers.

## Resume safely

A SessionStart hint provides a task key. Set CTX_TASK_ID on each task command.
Run `CTX_TASK_ID=TASK_KEY sh ~/.agents/bin/ctx.sh init` once for a new task, then
maintain its bounded CONTEXT.md with the workspace-context skill. The hook restores saved sections and
lists instruction paths for local targets. It does not parse conversations, write
records or grant permissions.

PostToolUse and Stop remind the agent to save after every 20 tool calls without a
save. They keep one small counter per session in
`~/.local/state/agent-workspaces/calls` and stay silent on any error. Codex skips
a new or changed hook until the user trusts it.

Run the commands below from the project directory. `continuity.py` stands for
`/usr/bin/python3 -I ~/.agents/bin/continuity.py`. When a host omits the
SessionStart context, `continuity.py current` uses CTX_TASK_ID or derives the key
from the current Codex thread or Claude Code session. A different session must
select the intended task before resuming it.

An empty CTX_TASK_ID addresses the original project. Keep existing records there.
Use `continuity.py tasks` to list task keys and modification times only.
To resume a known task across sessions, set CTX_TASK_ID to that key when starting
the host. Never guess from recency. Check the project and worktree first.

Keep the requested end state and evidence in Objective, and the required order,
exclusions and corrections in Constraints. For work across repositories add
`## Targets` to the primary task record with one `- /absolute/directory` per
additional active directory. Keep this section local. Handoffs include only
the five summary fields. Rebind local paths on the receiving device.
Run `continuity.py scope` from the primary directory to locate candidate
rules. Read the applicable files and their references. The index uses file
metadata and branch identity, so review imported rules and actual revisions
separately. It does not discover unlisted repositories.

Before delegating use `continuity.py stamp` with the active key. Compare the
saved value using `continuity.py check VALUE` before accepting a result.
A mismatch requires review of current scope. The comparison is advisory unless
the caller checks its exit status. It cannot prove compliance with natural language.

Prefer completion events. When unavailable, run
`/usr/bin/python3 -I ~/.agents/bin/observe.py --idle SECONDS -- command ...` with a short, read-only probe producing one JSON object, e.g.
`{"state":"running","completed":2}`. Increase completed only on real milestones.
The command returns 0 for done, 1 for failed or cancelled, 2 for unknown progress
or probe failure, 3 for `{"state":"needs-input"}`. Notify the user immediately
when their action is required, before waiting. Diagnose status independently on
exit 2. Never relaunch the job merely because observation ended. This wrapper cannot govern unrelated commands.

## Verify

Run `/usr/bin/python3 -I checks/pilot.py` in the temporary checkout after changes to these
boundaries, and `/usr/bin/python3 -I checks/handoff.py` after changes to handoff. Confirm the active adapter references, approved configuration diff,
and original project records. Test actual loading during normal use after a fresh
start and compaction, separately for each host. Report untested behavior, backup
location and unresolved conflicts. Do not install optional plugins automatically.

## Optional macOS refresh

After checking the repository and its access controls, run
`/usr/bin/python3 -I ~/.agents/bin/refresh.py --install` as the logged-in user.
This opts in to future code and instruction changes on the selected origin.
Only enable it for a trusted GitHub HTTPS origin with noninteractive access.
The user LaunchAgent runs at login and hourly while logged in. It skips local
changes, other branches and origin changes, and refuses divergent history. An
uncommitted edit or an unpushed commit in `~/.agents` therefore stops every update
until it is on origin main or removed.
It never transfers task summaries. Inspect the last outcome in
`~/.local/state/agent-workspaces/refresh.json`. A failed check retries on the
next run. To disable it, boot out the job with
`launchctl bootout gui/$(id -u)/local.agent-workspaces.refresh` and move
`~/Library/LaunchAgents/local.agent-workspaces.refresh.plist` out of LaunchAgents.
