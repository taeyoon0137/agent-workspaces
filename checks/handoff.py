"""Offline handoff checks. Two disposable homes, a stand-in ssh and synthetic data only."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TASK = "a" * 32

with tempfile.TemporaryDirectory(prefix="handoff-check-") as temp:
    base = Path(temp).resolve()

    def git(*args, cwd=base):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t.invalid", *args],
                       cwd=cwd, env=dict(HOME=temp, PATH="/usr/bin:/bin"), check=True, capture_output=True)

    def at(host, command, code=0):
        result = subprocess.run(["/bin/sh", "-c", command], cwd=base / host / "work", text=True, capture_output=True,
                                env=dict(HOME=str(base / host), PATH=f"{base}/shim:/usr/bin:/bin"), timeout=60)
        assert result.returncode == code, (host, command, result.returncode, result.stderr)
        return result.stdout.strip() if code == 0 else result.stderr.strip()

    def handoff(host, args, code=0, key=""):
        return at(host, f"CTX_TASK_ID={key} /usr/bin/python3 -I ~/.agents/bin/handoff.py {args}", code)

    def record(host, key, objective=""):
        ctx = f"CTX_TASK_ID={key} sh ~/.agents/bin/ctx.sh"
        path = Path(at(host, f"{ctx} init" if objective else f"{ctx} dir")) / "CONTEXT.md"
        if objective:
            text = path.read_text()
            for name in ("Objective", "Constraints", "State", "Next"):
                text = re.sub(rf"(## {name}\n)- .*", rf"\1- {objective} {name}", text)
            path.write_text(text)
        return path

    def pull(host, peer, objective, code=0):
        rows = json.loads(handoff(host, f"find --peer {peer}"))
        found = [row for row in rows if objective in row["objective"]]
        assert len(found) == 1, (objective, rows)
        return handoff(host, f"pull {found[0]['selection']} --peer {peer}", code)

    git("init", "-q", "seed")
    git("commit", "-q", "--allow-empty", "-m", "one", cwd=base / "seed")
    for host, peer in (("A", "B"), ("B", "A")):
        shutil.copytree(ROOT / "bin", base / host / ".agents/bin")
        (base / host / ".agents/AGENTS.md").write_text("synthetic")
        (base / host / ".agents/handoff-peers").write_text(peer + "\n")
        git("clone", "-q", "seed", f"{host}/work")
        git("remote", "set-url", "origin", "https://example.invalid/x/y.git", cwd=base / host / "work")
    (base / "shim").mkdir()
    (base / "shim/ssh").write_text(
        f'#!/bin/sh\nshift 2; cd "{base}/$1" || exit 255\n'
        'exec /usr/bin/env -i HOME="$PWD" PATH=/usr/bin:/bin /bin/sh -c "$2"\n')
    (base / "shim/ssh").chmod(0o755)

    source = record("A", TASK, "ALPHA")
    assert TASK in pull("B", "A", "ALPHA")
    copy = record("B", TASK)
    assert "ALPHA Constraints" in at("B", f"CTX_TASK_ID={TASK} /usr/bin/python3 -I ~/.agents/bin/continuity.py current")
    copy.write_text(copy.read_text().replace("ALPHA State", "ALPHA returned"))
    digest = handoff("B", "preview", key=TASK).splitlines()[-1]
    handoff("B", f"send {digest} --peer A", key=TASK)
    handoff("A", f"accept {digest}")
    assert "ALPHA returned" in source.read_text()
    print("PASS find, pull, send and accept")

    source.write_text(source.read_text().replace("ALPHA returned", "ALPHA edited on A"))
    copy.write_text(copy.read_text().replace("ALPHA returned", "ALPHA edited on B"))
    assert "Conflict" in pull("A", "B", "ALPHA", code=1)
    assert "edited on A" in source.read_text() and "edited on B" in copy.read_text()
    print("PASS conflicting edits keep both copies")

    whole = record("A", "", "GAMMA")
    key = re.search("[0-9a-f]{32}", pull("B", "A", "GAMMA"))[0]
    borrowed = record("B", key)
    borrowed.write_text(borrowed.read_text().replace("GAMMA State", "GAMMA returned"))
    pull("A", "B", "GAMMA")
    assert "GAMMA returned" in whole.read_text() and not record("A", key).exists()
    assert f"Already accepted: {whole}" in pull("A", "B", "GAMMA")
    rows = [json.loads(line) for line in handoff("A", "list").splitlines()]
    old = [row for row in rows if row["task"] == key and row["status"] == "superseded"]
    assert len(old) == 1 and "later version" in handoff("A", f"accept {old[0]['digest']}", 1)
    borrowed.write_text(borrowed.read_text().replace("GAMMA returned", "GAMMA returned twice"))
    assert str(whole) in pull("A", "B", "GAMMA") and "returned twice" in whole.read_text()
    print("PASS a project summary returns to the project record")
