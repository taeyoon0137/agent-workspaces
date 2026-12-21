# Workspace installation

Use the approved public checkout. Never publish local configuration or assume
that installing a tool authorizes host or account changes.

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
   preferences, credentials, machine details and task data out of Git.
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
> When a question tool is blocked, ask directly in chat and hold only the
> dependent action. A missing adapter or blocked prompt cannot grant approval.

Merge a separate SessionStart group into Codex hooks.json or Claude settings.json
only where supported and approved. Never replace the existing hook list.
Check the executable paths on this device. Do not copy trust entries between hosts.

```json
{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"python3 -I \"$HOME/.agents/bin/continuity.py\" hook","timeout":5}]}]}}
```

Other candidate adapters are ~/.gemini/GEMINI.md, ~/.gemini/config/GEMINI.md,
~/.grok/AGENTS.md and ~/.copilot/copilot-instructions.md. Confirm host support
first. Do not claim support from directory presence. Run `sh bin/check-policy.sh Codex Claude` for the primary pair or omit host names
to identify missing references. It cannot confirm that a host executed a hook.

If installed, Claude Code can import the profile with `@~/.agents/PERSONAL.md` in CLAUDE.md.
Preserve device-specific instructions and any existing imports.
See [handoff setup](HANDOFF.md) for opt-in transfers.

## Resume safely

A SessionStart hint provides a task key. Set CTX_TASK_ID on each task command.
Run `sh ~/.agents/bin/ctx.sh init` once for a new task, then maintain its bounded
CONTEXT.md with the existing workspace skill. The hook restores saved sections
only. It does not parse conversations, write records or grant permissions.
An empty CTX_TASK_ID addresses the original project. Keep existing records there.
Use `bin/continuity.py tasks` to list task keys and modification times only.
To resume a known task across sessions, set CTX_TASK_ID to that key when starting
the host. Never guess from recency. Check the project and worktree first.

Before delegating use `bin/continuity.py stamp` with the active key. Compare the
saved value using `bin/continuity.py check VALUE` before accepting a result.
A mismatch requires review of current scope. The comparison is advisory unless
the caller checks its exit status. It cannot prove compliance with natural language.

Prefer completion events. When unavailable, run `bin/observe.py --idle SECONDS --
command ...` with a short, read-only probe producing one JSON object, e.g.
`{"state":"running","completed":2}`. Increase completed only on real milestones.
The command returns 0 for done, 1 for failed or cancelled, 2 for unknown progress
or probe failure. Diagnose status independently on exit 2. Never relaunch the job
merely because observation ended. This wrapper cannot govern unrelated commands.

## Verify

Run `python3 -I checks/pilot.py` in the temporary checkout after changes to these
boundaries. Confirm the active adapter references, approved configuration diff,
and original project records. Test actual loading during normal use after a fresh
start and compaction, separately for each host. Report untested behavior, backup
location and unresolved conflicts. Do not install optional plugins automatically.
## Optional macOS refresh

After checking the repository and its access controls, run
`/usr/bin/python3 -I ~/.agents/bin/refresh.py --install` as the logged-in user.
This opts in to future code and instruction changes on the selected origin.
Only enable it for a trusted GitHub HTTPS origin with noninteractive access.
The user LaunchAgent runs at login and hourly while logged in. It skips local
changes, other branches and origin changes, and refuses divergent history.
It never transfers task summaries. Inspect the last outcome in
`~/.local/state/agent-workspaces/refresh.json`. A failed check retries on the
next run. To disable it, boot out the job with
`launchctl bootout gui/$(id -u)/local.agent-workspaces.refresh` and move
`~/Library/LaunchAgents/local.agent-workspaces.refresh.plist` out of LaunchAgents.

When Codex omits SessionStart context, call
`/usr/bin/python3 -I ~/.agents/bin/continuity.py current` from the project.
It uses the bound task key or derives one from the current Codex thread.
A different session must select the intended task before resuming it.
