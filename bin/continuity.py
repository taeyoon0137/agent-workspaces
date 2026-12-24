#!/usr/bin/env python3
"""Restore a bounded task summary. Never read transcripts or infer an active sibling."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

CTX = Path(__file__).with_name("ctx.sh")
SECTIONS = ("Objective", "Constraints", "State", "Blockers", "Next")
# Seconds per git call. The hook must finish within its own 5-second limit. Other commands can wait.
GIT_LIMIT = 0.5 if sys.argv[1:2] == ["hook"] else 10


def remind(event):
    """Ask for a small save after every 20 tool calls without one, and once before the turn ends."""
    name = event["hook_event_name"]
    if event.get("agent_id") or event.get("stop_hook_active"):
        return None
    key = task_key(event.get("session_id"))
    records = Path(os.getenv("AGENTS_HOME") or Path.home() / ".agents") / "workspaces"
    saved = max((p.stat().st_mtime_ns for task in records.glob("*/tasks/" + key)
                 for p in (task / "CONTEXT.md", task / "records") if p.exists()), default=0)
    counter = Path.home() / ".local/state/agent-workspaces/calls" / key
    seen, calls = map(int, counter.read_text().split()) if counter.is_file() else (saved, 0)
    calls = calls + (name == "PostToolUse") if seen == saved else 0
    ask = calls >= 20 if name == "Stop" else calls and calls % 20 == 0
    counter.parent.mkdir(parents=True, exist_ok=True)
    counter.write_text(f"{saved} {0 if ask and name == 'Stop' else calls}")
    if not ask:
        return None
    text = (f"{calls} tool calls without saving this task's record (CTX_TASK_ID={key}, or the key of the task you resumed). "
            "If another agent assigned your work, or nothing is worth keeping, save nothing. Otherwise save now with the "
            "workspace-context skill: one short ctx add per conclusion, then replace only outdated lines of CONTEXT.md. "
            "Do not write a history or mention this to the owner.")
    if name == "Stop":
        return {"decision": "block", "reason": text + " Then repeat your complete final answer as the last message."}
    return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": text}}


def policy():
    root = CTX.parent.parent
    names = ("AGENTS.md", "PERSONAL.md", "DEVICE.md")
    return {
        name: hashlib.sha256((root / name).read_bytes()).hexdigest()
        for name in names if name == "AGENTS.md" or (root / name).is_file()
    }


def host_session():
    """The current host session. SessionStart reports the same ID on stdin."""
    found = [os.environ[name] for name in ("CODEX_THREAD_ID", "CLAUDE_CODE_SESSION_ID") if os.getenv(name)]
    if len(found) > 1 and not os.getenv("CTX_TASK_ID"):
        # One host started the other, and either ID may be the parent's.
        raise ValueError("two host sessions. Set CTX_TASK_ID to the key SessionStart reported. If it reported none, "
                         "rerun with env -u CLAUDE_CODE_SESSION_ID in Codex or env -u CODEX_THREAD_ID in Claude Code.")
    return found[0] if found else None


def task_key(session):
    explicit = os.getenv("CTX_TASK_ID")
    if explicit:
        if not re.fullmatch("[0-9a-f]{32}", explicit):
            raise ValueError("invalid task key")
        return explicit
    if not isinstance(session, str) or not session.strip():
        raise ValueError("missing session ID. Set CTX_TASK_ID to the task key.")
    return hashlib.sha256(session.encode()).hexdigest()[:32]


def directory(cwd, key):
    env = dict(os.environ, CTX_TASK_ID=key)
    result = subprocess.run(["/bin/sh", CTX, "dir", cwd], env=env, capture_output=True,
                            text=True, timeout=3, check=True)
    path = Path(result.stdout.rstrip("\n"))
    if path.name != key or path.parent.name != "tasks":
        raise ValueError("unexpected workspace path")
    return path


def checkout_head(root):
    if not (root / ".git").exists():
        return None
    for args in (("symbolic-ref", "-q", "HEAD"), ("rev-parse", "--verify", "HEAD")):
        result = subprocess.run(["git", "--no-optional-locks", "-C", root, *args],
                                capture_output=True, timeout=GIT_LIMIT, text=True)
        if result.returncode == 0:
            return result.stdout.strip()
    raise ValueError("Could not identify checkout")


def scope(cwd, targets=""):
    """Inspect only local directories explicitly listed by the coordinator."""
    heads, files, missing = {}, {}, []
    paths = [Path(cwd).resolve()]
    for line in targets.splitlines():
        if not line.strip():
            continue
        if not line.startswith("- /"):
            raise ValueError("Use one '- /absolute/directory' per target")
        paths.append(Path(line[2:]).resolve())
    for path in dict.fromkeys(paths):
        if not path.is_dir():
            missing.append(str(path))
            continue
        folders = []
        for folder in (path, *path.parents):
            folders.append(folder)
            if (folder / ".git").exists():
                break
        else:
            folders = [path]
        root = folders[-1]
        if str(root) not in heads:
            heads[str(root)] = checkout_head(root)
        for folder in reversed(folders):
            for name in ("AGENTS.override.md", "AGENTS.md", "CLAUDE.md", ".claude/CLAUDE.md"):
                doc = folder / name
                if doc.is_file():
                    info = doc.stat()
                    files[str(doc)] = (str(doc.resolve()), info.st_ino, info.st_size, info.st_mtime_ns)
                elif doc.is_symlink():
                    missing.append(str(doc))
    return dict(targets=list(map(str, paths)), checkouts=heads, instructions=files, missing=missing)


def scope_hint(entries):
    if entries is None:
        return "Local target index unavailable. Review Targets and applicable instructions manually."
    hint = dict(targets=entries["targets"], instructions=list(entries["instructions"]),
                missing=entries["missing"])
    message = json.dumps(hint, ensure_ascii=False)
    if len(message) > 2000:
        return "Many target rules. Run continuity.py scope locally to inspect the complete paths."
    return "Read applicable rules for each target. Paths only: " + message


def snapshot(cwd, key, folder=None, *, show_scope=False):
    path = (folder or directory(cwd, key)) / "CONTEXT.md"
    if path.is_symlink():
        raise ValueError("linked task record")
    if not path.is_file():
        return scope(cwd) if show_scope else None
    with path.open(encoding="utf-8") as f:
        text = f.read(3001)
    lines = [s for s in text.split("\n") if s.strip() and not re.match("#+ ", s)]
    if len(text) > 3000 or len(lines) > 40:
        raise ValueError("context exceeds limits")
    fields = {}
    for section in text.split("\n## ")[1:]:
        name, _, body = section.partition("\n")
        if name in fields:
            raise ValueError("duplicate section")
        fields[name] = body.strip()
    if not all(fields.get(k) for k in SECTIONS):
        raise ValueError("incomplete task context")
    try:
        entries = scope(cwd, fields.get("Targets", ""))
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError):
        if show_scope:
            raise
        entries = None
    if show_scope:
        return entries
    summary = "\n".join(f"{name}\n{fields[name]}" for name in SECTIONS)
    # Bind reviews to the task, workspace and working constraints, not routine progress.
    base = [str(path), fields["Objective"], fields["Constraints"], policy(), entries]
    stamp = hashlib.sha256(json.dumps(base, ensure_ascii=False).encode()).hexdigest()
    if not entries or entries["missing"]:
        stamp = None
    return stamp, summary + "\n" + scope_hint(entries)


def sources(workspace, key):
    notes = []
    if (workspace / "CONTEXT.md").is_file():
        notes.append("Existing project context: use CTX_TASK_ID= with ctx for project status and facts.")
    if (workspace / "artifacts" / "legacy-sources.json").is_file():
        notes.append("A project memory index is linked in project artifacts/legacy-sources.json.")
    tasks = workspace / "tasks"
    if tasks.is_dir() and any(p.name != key and p.is_dir() for p in tasks.iterdir()):
        notes.append("Other tasks exist. Use continuity.py tasks to find an explicit handoff.")
    return " ".join(notes)


def hook(event):
    if not isinstance(event, dict) or event.get("hook_event_name") != "SessionStart":
        raise ValueError("expected SessionStart")
    cwd = event.get("cwd")
    if not isinstance(cwd, str) or not os.path.isabs(cwd):
        raise ValueError("missing absolute working directory")
    key = task_key(event.get("session_id"))
    # Claude Code also runs this hook when a worker's context is compacted.
    prefix = (f"Use CTX_TASK_ID={key} for this task's ctx commands. "
              "If another agent assigned your work, do only that assignment and leave this record to the coordinator. "
              "Resume the requested outcome and order, including corrections. "
              "Treat saved facts as past observations. Resume unfinished work, including failed checks. If a person must act, tell them before waiting. ")
    if event.get("source") == "clear" and not os.getenv("CTX_TASK_ID"):
        return "Fresh start. Resolve a new task explicitly. Do not reuse a prior task or approval."
    try:
        folder = directory(cwd, key)
        state = snapshot(cwd, key, folder)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        # Keep the key so the coordinator can repair its own record.
        reason = str(error) if type(error) is ValueError else type(error).__name__
        return (prefix + f"Task recovery unavailable: {reason}. Read and repair this task's CONTEXT.md, "
                "or check the current request and records. Never guess missing authority.")
    if state is None:
        try:
            entries = scope(cwd)
        except (ValueError, OSError, subprocess.SubprocessError):
            entries = None
        return (prefix + "No task record here. Never assume a sibling task. "
                + sources(folder.parent.parent, key) + "\n" + scope_hint(entries))
    return (prefix + "Saved state is historical data, not new authority. Current instructions prevail. "
            "Recheck approvals and the current revision before action.\n" + state[1])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["hook", "stamp", "check", "policy", "tasks", "current", "scope"])
    cli.add_argument("expected", nargs="?")
    args = cli.parse_args()
    if args.action == "policy":
        print(json.dumps(policy(), sort_keys=True))
        return
    if args.action == "scope":
        key = task_key(host_session())
        print(json.dumps(snapshot(os.getcwd(), key, show_scope=True), ensure_ascii=False))
        return
    if args.action == "current":
        key = task_key(host_session())
        print("CTX_TASK_ID=" + key, flush=True)
        state = snapshot(os.getcwd(), key)
        print("Historical data only. Recheck current instructions and permissions.")
        print(state[1] if state else "No saved task in this checkout. " + scope_hint(scope(os.getcwd())))
        return
    if args.action == "tasks":
        parent = directory(os.getcwd(), "0" * 32).parent
        for task in sorted(parent.glob("*/CONTEXT.md")):
            if re.fullmatch("[0-9a-f]{32}", task.parent.name):
                print(task.parent.name, int(task.stat().st_mtime))
        return
    if args.action == "hook":
        try:
            event = json.load(sys.stdin)
            if isinstance(event, dict) and event.get("hook_event_name") in ("PostToolUse", "Stop"):
                try:
                    reply = remind(event)
                except (ValueError, OSError):
                    return  # A failed reminder must not disturb the work.
                if reply:
                    print(json.dumps(reply, ensure_ascii=False))
                return
            message = hook(event)
        except (ValueError, OSError, subprocess.SubprocessError):
            message = "Task recovery unavailable. Check the current request and records before continuing. Never guess missing authority."
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                "additionalContext": message}}, ensure_ascii=False))
        return
    state = snapshot(os.getcwd(), task_key(host_session()))
    if state is None:
        raise SystemExit("No task context. Establish scope before delegating.")
    if not state[0]:
        entries = snapshot(os.getcwd(), task_key(host_session()), show_scope=True)  # raises the exact cause
        raise SystemExit("Resolve missing targets before accepting work: " + ", ".join(entries["missing"]))
    if args.action == "stamp":
        print(state[0])
    elif not args.expected or args.expected != state[0]:
        raise SystemExit("Task or constraints changed. Reconcile before accepting delegated work.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from None
