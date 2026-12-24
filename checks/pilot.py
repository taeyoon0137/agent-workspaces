"""Offline behavioral checks. Only synthetic data and disposable directories."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "bin"


def run(name, *args, stdin="", code=0, **env):
    result = subprocess.run([BIN / name, *args], input=stdin, text=True, capture_output=True,
                            env=dict(base, **env), timeout=6)
    assert result.returncode == code, (name, args, result.returncode, result.stderr)
    return result.stdout.strip()


def start(session, source="startup", **env):
    event = dict(hook_event_name="SessionStart", session_id=session, source=source, cwd=os.getcwd())
    reply = run("continuity.py", "hook", stdin=json.dumps(event), **env)
    output = json.loads(reply)["hookSpecificOutput"]
    assert output["hookEventName"] == "SessionStart"
    return output["additionalContext"]


def task(session):
    return start(session).split("CTX_TASK_ID=")[1][:32]


with tempfile.TemporaryDirectory(prefix="policy-pilot-") as home:
    os.chdir(home)
    base = dict(HOME=home, AGENTS_HOME=home + "/.agents", PATH=os.environ["PATH"])
    legacy = Path(run("ctx.sh", "init"))
    initial = (legacy / "CONTEXT.md").read_bytes()
    synced = Path(home, "Documents")
    synced.mkdir()
    Path(home, "linked").symlink_to(synced)
    for place in (synced / "agents", Path(home, "linked"), Path(home, "linked/new"), Path(home, "Desktop"), Path(home, "Library/Mobile Documents/agents"),
                  Path(home, "Library/CloudStorage/agents")):
        run("ctx.sh", "init", AGENTS_HOME=str(place), code=1)
    assert not list(synced.iterdir()) and not Path(home, "Desktop").exists() and not Path(home, "Library").exists()
    keys = [task("codex-A"), task("claude-B")]
    assert keys[0] != keys[1]
    for key, marker in zip(keys, ("ALPHA", "BETA")):
        p = Path(run("ctx.sh", "init", CTX_TASK_ID=key)) / "CONTEXT.md"
        assert p.parent == legacy / "tasks" / key
        p.write_text(p.read_text().replace("## Objective\n", "## Objective\n- " + marker + "\n"))
    a, b = keys
    assert "BETA" not in start("codex-A", "compact")
    assert "ALPHA" not in start("claude-B", "resume")
    assert "ALPHA" not in start("new")
    assert "ALPHA" not in start("codex-A", "clear")
    assert "Existing project context" in start("new")
    assert set(run("continuity.py", "tasks").split()[::2]) == set(keys)
    assert "AGENTS.md" in json.loads(run("continuity.py", "policy"))
    assert "BETA" in start("other", CTX_TASK_ID=b)
    assert "unavailable" in start("other", CTX_TASK_ID="../../other")
    stamp = run("continuity.py", "stamp", CTX_TASK_ID=a)
    p = legacy / "tasks" / a / "CONTEXT.md"
    p.write_text(p.read_text().replace("## State\n", "## State\n- building\n"))
    run("continuity.py", "check", stamp, CTX_TASK_ID=a)
    for host in (dict(CODEX_THREAD_ID="codex-A"), dict(CLAUDE_CODE_SESSION_ID="codex-A")):
        assert run("continuity.py", "current", **host).startswith("CTX_TASK_ID=" + a)
        run("continuity.py", "check", stamp, **host)
    both = dict(CODEX_THREAD_ID="codex-A", CLAUDE_CODE_SESSION_ID="claude-B")
    run("continuity.py", "current", **both, code=1)
    assert run("continuity.py", "current", **both, CTX_TASK_ID=b).startswith("CTX_TASK_ID=" + b)
    p.write_text(p.read_text().replace("## Constraints\n", "## Constraints\n- do not publish\n"))
    assert "do not publish" in start("codex-A", "compact")
    run("continuity.py", "check", stamp, CTX_TASK_ID=a, code=1)
    run("ctx.sh", "check", CTX_TASK_ID=a)
    saved = p.read_text()
    for broken in (saved.replace("\n## Blockers\n", "\n## State\n- again\n\n## Blockers\n"),
                   saved.split("## Next\n")[0] + "## Next\n\n## Targets" + saved.split("## Targets")[1],
                   saved + "-\n" * 40 + "last"):
        p.write_text(broken)
        assert "unavailable" in start("codex-A", "resume")
        run("ctx.sh", "check", CTX_TASK_ID=a, code=1)
    p.write_text(saved + "\n## 가나\n- one\n\n## 다라\n- two\n")
    run("ctx.sh", "check", CTX_TASK_ID=a, LC_ALL="en_US.UTF-8")
    p.write_text(saved)
    assert (legacy / "CONTEXT.md").read_bytes() == initial
    repo = Path.cwd().resolve() / "second repo"
    folder = repo / "api"
    folder.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", repo], check=True, env=base)
    (repo / "AGENTS.md").write_text("private instruction body")
    rules = folder / "CLAUDE.md"
    rules.write_text("initial rules")
    p.write_text(p.read_text().replace("## Targets\n", f"## Targets\n- {folder}\n"))
    recovered = start("codex-A", "compact")
    assert str(rules) in recovered and str(repo / "AGENTS.md") in recovered
    assert "private instruction body" not in recovered and str(repo) not in start("claude-B")
    assert str(rules) in json.loads(run("continuity.py", "scope", CTX_TASK_ID=a))["instructions"]
    stamp = run("continuity.py", "stamp", CTX_TASK_ID=a)
    run("continuity.py", "check", stamp, CTX_TASK_ID=a)
    rules.write_text("changed server rules")
    run("continuity.py", "check", stamp, CTX_TASK_ID=a, code=1)
    p.write_text(p.read_text().replace(str(folder), "bad target"))
    assert "ALPHA" in start("codex-A", "compact")
    run("continuity.py", "stamp", CTX_TASK_ID=a, code=1)
    print("PASS scoped recovery, changed instructions and invalid targets")
    p.write_text("incomplete")
    broken = start("codex-A", "resume")
    assert "unavailable" in broken and a in broken
    shown = subprocess.run([BIN / "continuity.py", "current"], text=True, capture_output=True,
                           env=dict(base, CODEX_THREAD_ID="codex-A"), timeout=6)
    assert shown.returncode == 1 and a in shown.stdout, shown
    print("PASS independent tasks, explicit handoff, compaction, stale work, invalid state, legacy preservation")

    (legacy / "CONTEXT.md").write_text(f"# Old notes\n- Path: `{home}`\n")
    run("ctx.sh", "migrate")
    assert set(run("continuity.py", "tasks").split()[::2]) == set(keys)
    run("ctx.sh", "add", "fact", "two\nlines", code=1)
    (legacy / "FACTS.md").write_text("written by hand\n")
    kept = Path(run("ctx.sh", "add", "fact", "kept", stdin="x"))
    assert (legacy / "artifacts/FACTS.hand-written.md").read_text() == "written by hand\n"
    (kept.parent / "F-9999-gone.md").symlink_to("missing")
    run("ctx.sh", "add", "fact", "after", stdin="x")
    index = (legacy / "INDEX.md").read_text()
    assert "| kept |" in index and "| after |" in index
    run("ctx.sh", "check", code=1)
    fresh = Path(home) / "fresh"
    fresh.mkdir()
    run("ctx.sh", "init", str(fresh), CTX_TASK_ID=a)
    run("ctx.sh", "add", "fact", "lost", str(fresh), stdin="x", code=1)
    print("PASS legacy migration keeps task records and hand-written facts, one bad record does not hide the others, "
          "unsaved records are reported as failures")

    def watch(body, code=0, idle="0.5"):
        return run("observe.py", "--idle", idle, "--probe-limit", "0.3", "--",
                   sys.executable, "-I", "-c", body, code=code)

    started = time.monotonic()
    assert watch('print(\'{"state":"done"}\')', idle="60") == "done"
    assert watch('print(\'{"state":"needs-input"}\')', 3, idle="60") == "needs-input"
    assert time.monotonic() - started < 3
    assert watch('print(\'{"state":"cancelled"}\')', 1) == "cancelled"
    assert watch('print(\'{"state":"running","completed":1}\')', 2) == "unconfirmed"
    assert watch('import time;time.sleep(3)', 2) == "probe-unavailable"
    print("PASS immediate completion, cancellation, repeated progress, hung probe")
