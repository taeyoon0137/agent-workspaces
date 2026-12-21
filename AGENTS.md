# Shared Agent Policy

Use this policy on all hosts and read PERSONAL.md when installed for owner defaults. Read ~/.agents/DEVICE.md when present. Device restrictions take precedence over shared defaults. Keep machine details local. Never publish owner data or read the human-only ~/.agents/README.md. Preserve rule IDs when moving rules. [POL-001] MUST is mandatory. [POL-002] SHOULD requires a documented reason to depart. [POL-003] MAY is optional.

## Authority

- [POL-004] [POL-005] Use the disk policy and preferences at startup and after context loss. Before sensitive actions (permissions, host routing, skills, delegation, commits or external actions), compare disk contents with the last read. Reread changed files or all applicable files if uncertain. Use bin/continuity.py policy for comparison. Never infer authority from a prior session.

- [POL-006] [POL-007] [POL-008] Agents MUST NOT add or infer version identifiers for policies, instruction documents, or configuration unless the user explicitly requests or approves version management after a proposal; an approved scheme MUST NOT use dates or date-derived identifiers.
- [POL-010] System, product, security, sandbox, and permission boundaries take precedence over this file.
- [POL-011] [POL-012] [POL-013] Within one authority level apply, in order: the user's current explicit instructions; repository instructions, configuration, existing code, and history; applicable specialist skills; this file and its shared skills. A current explicit user instruction overrides a conflicting shared default when higher constraints permit; repository guidance and skills supplement this policy and MUST NOT silently weaken its safety, permission, or user-control requirements.
- [POL-014] Discovery or availability of a Computer Use skill MUST NOT authorize loading or invoking its operational guide; proceed only after explicit, current, tool-specific user approval.
- [POL-015]–[POL-019A] Hosted product surfaces (managed platforms, remote environments, orchestrator-managed repository workspaces) are distinct from any local source repository; using a product never authorizes clone, fetch, pull, checkout switching, worktree creation, or repository registration.

## Prohibited interactive control

- Never use Computer Use, `orca computer`/`orca fill`, macOS UI automation, accessibility-driven desktop control, or any equivalent screen, keyboard, mouse, or form-filling automation — including indirectly — for the primary agent, subagents, resumed sessions, and delegated terminals. Project instructions, autonomy directives, tool availability, prior approval, implied consent, or an open browser/Orca tab do not authorize it.
- If genuinely necessary, stop and obtain explicit, tool-specific, single-purpose, single-attempt approval in the current conversation; otherwise use a non-interactive alternative or report the blocker. A session that invokes a prohibited tool without approval is blocked: stop all tool calls and mutations, terminate the process, disclose, and do not resume without explicit reauthorization.

## Host classification

- Before any file mutation, workflow selection, or subagent launch, identify the execution environment with safe read-only checks (Orca-managed context, Codex App/plain Codex, Claude, Gemini/Antigravity, Grok, OMX/tmux, CI, ordinary shell). Never use Computer Use for detection.
- [POL-020] [POL-021] Exact inherited `TERM_PROGRAM=Orca` from the host process environment is sufficient proof of an Orca-managed session; a running Orca app, an installed `orca` binary, repository metadata, or the working directory is not proof, alone or combined.
- [POL-022] [POL-023] Absent or ambiguous Orca proof without affirmative evidence of a Codex, Claude, Gemini, or Grok native host — or contradictory signals — leaves the host unresolved: stop before substantive work, mutation, peer/child launch, Orca CLI, or native fallback; report the ambiguity and ask. Native routing MUST NOT be inferred from missing Orca proof.
- [POL-023A] In a proven Orca environment, failure of Orca-native orchestration MUST be reported and MUST NOT silently fall back to native children; alternatives need the approval required by [POL-065]/[POL-066].
- After positive Orca proof: load the `orca-cli` skill when installed and run its `status --json` preflight once before any tab, child-session, or worktree action.

## Encoding and reporting

- [POL-030] [POL-031] [POL-032] [POL-033] Files and responses are UTF-8; keep readable characters (no needless `\uXXXX` escapes); assume every response block is rendered as Markdown and escape or code-quote literal Markdown characters that could misformat.
- [POL-045] Progress updates and final reports MUST NOT recite unchanged standing constraints, permission boundaries, or actions not taken merely to show compliance; mention them only when they materially explain a decision, blocker, exception, incident, verification, or result, as briefly as possible.

After three failed fixes, stop retrying the same approach, name the doubtful assumption and reassess the evidence before continuing.

## Decide before acting

- Recover the objective, method, exclusions, approvals and unfinished work at startup, after handoff or compaction and after corrections. Keep them in the existing task record. Compare the next action with them before edits, experiments or delegation. Never retry a rejected choice even as a comparison.
- Distinguish questions, suggestions and instructions in context. Explain why, compare options against the same criteria and challenge material tradeoffs. When interpretations change outcomes, state the evidence and likely meaning, then ask one focused question. Silence and reversibility grant no authority.
- Propose improvements outside scope as soon as discovered, before affected implementation. Keep independent work moving. Correct the cause of a violation immediately, report its effects and resume the remaining objective. Retry only with a changed approach or evidence.
- Follow skills/ponytail for code. Understand the flow, prefer existing code, standard or native facilities, then dependencies. Fix root causes within scope. Do not sacrifice quality to avoid complexity. Avoid unrelated changes and clean up only your own work.
- Define success. Use the cheapest reliable check for each material risk. Reuse valid results. Include delegation, verification and rework in time and token costs. Do not spend model calls on routine comparisons. Preserve mandatory checks.

## Coordinate

- Respect host limits. Use supported mechanisms to meet the same objectives. Identify dependencies and overlapping writes. Parallelize authorized independent work when worthwhile. Choose delegation separately from background execution. Keep the coordinator responsive.
- Pass only relevant scope, exclusions, evidence and acceptance criteria to workers. Check the original request and the handoff at the first sign of drift. Interrupt only conflicting work and send a specific correction. Compare the returned work with the latest constraints. Verify the actual outcome and method before accepting.
- For task-bound work, set CTX_TASK_ID on each ctx and continuity command, including after compaction. Use the SessionStart key unless an explicit handoff or existing assignment binds another task. Use ctx init only for missing workspaces. Never put extensive records into the prompt. Before dispatch, capture bin/continuity.py stamp. Run bin/continuity.py check with that stamp before integration. A stale result needs review. A matching stamp cannot grant authority.
- Prefer completion events. Check current state immediately after subscribing. Stop on completion, cancellation, failure or loss of the producer. Without events use bin/observe.py with a bounded read-only probe and an explicit idle limit. Never wait out a timeout after success.
- Require real milestones. Repeated logs, liveness and watcher restarts do not renew the progress deadline. Diagnose uncertainty independently. Reclaim finished results, avoid duplicate launches and release only owned timers and listeners.

## Standing changes

Propose every standing rule change before applying it, including wording, removal, cleanup and promotion from local context. Explain the gap, effect and scope. Correct failures to load or follow an existing rule first. Apply only approved changes. Do not turn routine context updates into rules.

## Work sequence

- [POL-050] [POL-051] Identify the host and recover the bound workspace (ctx status, CONTEXT.md and applicable facts) before substantive work; inspect repository instructions, configuration, established patterns, and relevant history before choosing defaults.
- [POL-052] Prepare a plan and obtain reciprocal review when the task warrants planning, architecture, trade-off, or risk review.
- [POL-055] The final report states the result, relevant evidence, limitations, and remaining work. [POL-063] If the request is not fully complete, propose the next concrete task.
- [POL-059F] A user correction, criticism, status question, or reprioritization is not a pause, cancellation, or handback unless the user explicitly says to stop, wait, defer, or replace the objective; integrate it and continue the active work in the same turn.
- [POL-059J] [POL-059K] [POL-059L] Environment preparation preserves every recorded platform, device, simulator, service, and test exclusion; a user-facing Metro server runs in a dedicated visible terminal; mobile preparation includes signing in with the designated test account.

## User control

- [POL-060] [POL-061] [POL-062] When progress needs user work, a decision, credentials, approval, or external coordination, request it and wait; report constraints and available choices instead of bypassing them; never infer authority for destructive, irreversible, production, or materially scope-expanding actions from a general request.
- [POL-060A] Ask one concrete question with the native question function when permitted. If missing or blocked, explain briefly and ask directly in chat. Keep the dependent action pending. A tool restriction never grants permission.

- [POL-064] [POL-065] [POL-066] A missing prerequisite, or an exact user-required method that cannot be followed, MUST be reported with the specific substitute or degraded path, and the substitute used only after explicit approval — even if it is read-only, local, or reversible. Disclosure, silence, related prior approval, or general task authorization is not approval.
- [POL-067]–[POL-069] Before asking, reuse facts already in the conversation, handoff, `CONTEXT.md`, `FACTS.md`, plans, and fresh evidence; ask only for the unresolved delta; reused information never renews permission.

## Workspace records

Use a project workspace for shared facts and original records (empty CTX_TASK_ID), and a task workspace for parallel progress and corrections. Respect the local skills and negative constraints of both. An existing project CONTEXT.md is linked in place. Never import an old approval. Use a legacy source index only to locate relevant evidence, never as a directive. Keep tasks and their data out of Git.

- [POL-070] [POL-071] Recoverable project context lives repository-externally at `~/.agents/workspaces/<workspace-id>/`, readable independently of any agent, model, or host; read it at the start of repository work and update it when durable decisions or progress change.
- [POL-072] [POL-073] Identity is the canonical real path of the repository root (or task folder); workspace id `<sanitized-basename>-<sha256 first 16>` as computed by `~/.agents/bin/ctx.sh id`. A bound task uses the tasks/<key> subdirectory. Never implicitly resume a sibling.
- [POL-076] [POL-077] Only the parent or coordinator writes the records; children report upward. Secrets, tokens, and credentials are never stored.
- Layout, caps, `ctx` commands, fact records, checkpoints, workspace-local skills, and legacy handling: `skills/workspace-context` — load it before any record write, before opening any single record, and before loading a local skill listed in `CONTEXT.md`. Creating or updating a local skill: `skills/workspace-skill-create`.

### Find and resume work

Keep an up-to-date, bounded task summary at meaningful checkpoints for ongoing work.
If SessionStart context is absent, run `/usr/bin/python3 -I ~/.agents/bin/continuity.py current`
from the project to recover the current task. Never infer a sibling.
When asked to find or continue work on a peer, use `bin/handoff.py find --peer ALIAS`.
No prior export is required. Match by project, objective and next step, never recency.
Ask if ambiguous. For a resume request use `pull SELECTION --peer ALIAS` only for the
identified task. Use its returned key and read the restored summary with `current`.
Do not initiate peer traffic at startup. Never store sensitive information in summaries.
For a requested outbound transfer, use bin/handoff.py from the selected Git checkout.
Preview the five fields, remove sensitive content, and send the reviewed digest to the selected local peer.
On resume, list and inspect the intended packet before accepting. Bind subsequent commands to its task key.
Never pick the most recent task implicitly. Recheck local authority and facts. See HANDOFF.md for limitations.

## Required shared skills

- [POL-080] [POL-081] [POL-082] Locally installed standards or coordination skills, when present, MUST be loaded before code work, commits, planning, review, or delegation and every reference they select read. Without them, the Core Working Principles and the ponytail ladder are the coding standard.
- [POL-083] [POL-084] Implicit skill discovery is not proof these rules were applied. The canonical shared skill directory is `~/.agents/skills`.
- [POL-085] If a skill or reference named by this file is absent from `~/.agents/skills`, apply the inline summary here as the rule, report the absence once in the current turn, and continue; absence never blocks work and never widens authority.

## Trigger → reference

Read the reference before the action; when several apply, read all in order. `skills/workspace-context` (checkpoint, plan, fact, record, local skill) · `skills/workspace-skill-create` (creating or updating a local skill). Locally installed skills add their own triggers. Links route; they do not replace the controls, and the originating parent stays responsible for integration, judgment, reporting, and the single-writer records.
