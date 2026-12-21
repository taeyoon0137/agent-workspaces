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
    p.write_text(p.read_text().replace("## Constraints\n", "## Constraints\n- do not publish\n"))
    assert "do not publish" in start("codex-A", "compact")
    run("continuity.py", "check", stamp, CTX_TASK_ID=a, code=1)
    run("ctx.sh", "check", CTX_TASK_ID=a)
    assert (legacy / "CONTEXT.md").read_bytes() == initial
    p.write_text("incomplete")
    assert "unavailable" in start("codex-A", "resume")
    print("PASS independent tasks, explicit handoff, compaction, stale work, invalid state, legacy preservation")

    def watch(body, code=0, idle="0.5"):
        return run("observe.py", "--idle", idle, "--probe-limit", "0.3", "--",
                   sys.executable, "-I", "-c", body, code=code)

    started = time.monotonic()
    assert watch('print(\'{"state":"done"}\')', idle="60") == "done"
    assert time.monotonic() - started < 3
    assert watch('print(\'{"state":"cancelled"}\')', 1) == "cancelled"
    assert watch('print(\'{"state":"running","completed":1}\')', 2) == "unconfirmed"
    assert watch('import time;time.sleep(3)', 2) == "probe-unavailable"
    print("PASS immediate completion, cancellation, repeated progress, hung probe")
