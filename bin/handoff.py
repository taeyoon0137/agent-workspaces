#!/usr/bin/env python3
"""On-demand task discovery and handoff between trusted machines."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

os.umask(0o077)
BIN = Path(__file__).resolve().parent
STORE = Path.home() / ".local/state/agent-handoff"
FIELDS = ("Objective", "Constraints", "State", "Blockers", "Next")


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()


def run(*cmd):
    return subprocess.check_output(cmd, text=True, timeout=8).strip()


def git(*args):
    return run("git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args)


def project():
    url = git("remote", "get-url", "origin")
    match = re.fullmatch(r"(?:https://|git@|ssh://git@)([\w.-]+)[:/]([\w./-]+)", url)
    require(match, "Use a named Git origin without embedded credentials.")
    return digest((match[1].lower() + "/" + match[2].removesuffix(".git")).encode())


def workspace(key):
    require(re.fullmatch("[a-f0-9]{32}", key), "Select one task with CTX_TASK_ID.")
    os.environ["CTX_TASK_ID"] = key
    p = Path(run("sh", BIN / "ctx.sh", "dir"))
    require(p.resolve() == p and not (p / "CONTEXT.md").is_symlink(), "Linked task path.")
    return p


def fields(text):
    require(len(text) <= 3000 and sum(1 for s in text.split("\n") if s.strip() and not re.match("#+ ", s)) <= 40 and
            all(len(s) <= 160 for s in text.splitlines()), "Summary exceeds ctx limits.")
    parts = {}
    for block in text.split("\n## ")[1:]:
        name, _, value = block.partition("\n")
        require(name not in parts, "Duplicate section.")
        parts[name] = value.strip()
    require(all(k in parts for k in FIELDS), "Missing section. The summary needs: " + ", ".join(FIELDS))
    return {k: parts[k] for k in FIELDS}


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, path)


def receipt(folder):
    head = folder / ".handoff"
    return head.read_text().strip() if head.exists() else ""


def destination(obj, token):
    """The local record a packet belongs to. A project summary goes back to the project folder it left."""
    folder = workspace(obj["task"])
    project_folder = folder.parent.parent
    # Match receipts, not paths. Both machines may use the same path for different records.
    head = receipt(project_folder)
    return project_folder if head and head in (token, obj["base"]) else folder


def superseded(obj, token):
    """True when the project record already holds a later version of this packet."""
    head = receipt(workspace(obj["task"]).parent.parent)
    while head and (STORE / head).is_file():
        head = json.loads((STORE / head).read_bytes())["base"]
        if head == token:
            return True
    return False


def packet(key, folder):
    body = fields((folder / "CONTEXT.md").read_text())
    require(all(body.values()) and not any(v.startswith("- (") for v in body.values()),
            "Complete the task summary first.")
    return dict(task=key, project=project(), base=receipt(folder), commit=git("rev-parse", "HEAD"),
                dirty=bool(git("status", "--porcelain")), summary=body)


def inbox(token):
    require(re.fullmatch("[a-f0-9]{64}", token), "Invalid handoff digest.")
    return STORE / token


def lock(key):
    require(re.fullmatch("[a-f0-9]{32}", key), "Invalid task.")
    STORE.mkdir(parents=True, exist_ok=True)
    handle = (STORE / (key + ".lock")).open("a")
    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return handle


def accept(token, confirm=None):
    raw = inbox(token).read_bytes()
    require(digest(raw) == token, "Damaged packet.")
    obj = json.loads(raw)
    require(obj["project"] == project(), "Different Git project.")
    require(not superseded(obj, token), "The project record already holds a later version.")
    folder = destination(obj, token)
    key = obj["task"] if folder.name == obj["task"] else ""
    guard = lock(obj["task"])
    base = receipt(folder)
    require(not obj["dirty"] and obj["commit"] == git("rev-parse", "HEAD")
            and not git("status", "--porcelain"), "Uncommitted work or revision mismatch. Review only.")
    path = folder / "CONTEXT.md"
    if token == base:
        require(fields(path.read_text()) == obj["summary"], "Local task changed. Review both.")
        print("Already accepted:", key or path)
        return
    require(set(obj["summary"]) == set(FIELDS) and all(isinstance(v, str) and v.strip()
            and "\n## " not in v for v in obj["summary"].values()), "Invalid summary.")
    if base:
        before = path.read_text()
        require(obj["base"] == base and fields(before) ==
                json.loads(inbox(base).read_bytes())["summary"], "Conflict. Both snapshots retained.")
    else:
        require(not obj["base"] and not folder.exists(), "Existing task or missing base. Review both.")
        if confirm:
            confirm()
        folder.mkdir(parents=True, exist_ok=False)
        run("sh", BIN / "ctx.sh", "init")
        before = path.read_text()
    blocks = before.split("\n## ")
    for i, block in enumerate(blocks):
        name = block.partition("\n")[0]
        if name in FIELDS:
            blocks[i] = name + "\n" + obj["summary"][name] + "\n"
    text = "\n## ".join(blocks)
    require(fields(text) == obj["summary"] and before == path.read_text(), "Task changed.")
    if base and confirm:
        confirm()
        require(before == path.read_text(), "Task changed during transfer.")
    write(path, text.encode())
    write(folder / ".handoff", token.encode())
    print((f"Resume with CTX_TASK_ID={key}." if key else f"Updated the project record. Read {path}.") + " Recheck permissions.")


def describe(task, summary, **metadata):
    print(json.dumps(dict(task=task, objective=summary["Objective"][:140],
                          next=summary["Next"][:140], **metadata), ensure_ascii=False))


def peer_name(alias):
    peers = (BIN.parent / "handoff-peers").read_text().splitlines()
    require(alias and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", alias)
            and alias in peers, "Choose an allowed SSH alias.")
    return alias


def query(peer, action, token="", expected=""):
    require(not token or re.fullmatch("[0-9a-f]{64}", token), "Invalid selection.")
    response = subprocess.check_output(
        ["ssh", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes", peer_name(peer),
         "/usr/bin/python3 -I ~/.agents/bin/handoff.py serve"],
        input=encode(dict(project=project(), action=action, token=token, expected=expected)), timeout=12)
    return json.loads(response)


def catalog(identity):
    # Only inspect bounded workspace headers. Never open record or transcript archives.
    root = Path.home() / ".agents/workspaces"
    for path in sorted([*root.glob("*/tasks/*/CONTEXT.md"), *root.glob("*/CONTEXT.md")]):
        legacy = path.parent.parent == root
        key = digest(str(path.parent).encode())[:32] if legacy else path.parent.name
        if not re.fullmatch("[0-9a-f]{32}", key) or path.resolve() != path or path.stat().st_size > 12000:
            continue
        try:
            text = path.read_text()
            match = re.search(r"^- Path: `([^`]+)`$", text, re.M)
            if not match or not Path(match[1]).expanduser().is_absolute():
                continue
            directory = Path(match[1]).expanduser()
            if not directory.is_dir():
                continue
            os.chdir(directory)
            if project() != identity:
                continue
            expected = workspace(key)
            if (expected.parent.parent if legacy else expected) != path.parent:
                continue
            summary = fields(text)
            if any(not v or v.startswith("- (") for v in summary.values()):
                continue
            yield path.parent, key, summary
        except (KeyError, ValueError, OSError, subprocess.SubprocessError, SystemExit):
            continue


def serve():
    request = json.loads(sys.stdin.buffer.read(1024))
    identity, action = request["project"], request["action"]
    require(action in ("find", "fetch", "claim"), "Unknown request.")
    rows = []
    for folder, key, summary in catalog(identity):
        selection = digest(encode([str(folder), summary, git("rev-parse", "HEAD")]))
        if action == "find":
            rows.append(dict(selection=selection, task=key, objective=summary["Objective"][:140],
                             next=summary["Next"][:140]))
        elif selection == request["token"]:
            with lock(key):
                obj = packet(key, folder)
                require(summary == obj["summary"], "Selection changed. Search again.")
                if action == "fetch":
                    print(encode(obj).decode())
                else:
                    data = encode(obj)
                    token = digest(data)
                    require(token == request["expected"] and not obj["dirty"], "Source changed.")
                    write(inbox(token), data)
                    write(folder / ".handoff", token.encode())
                    print(json.dumps(token))
                return
    require(action == "find", "Selection missing or changed. Search again.")
    print(json.dumps(rows, ensure_ascii=False))


def pull(peer, selection):
    obj = query(peer, "fetch", selection)
    data = encode(obj)
    token = digest(data)
    require(obj["project"] == project() and len(data) <= 20000, "Wrong project or oversized data.")
    write(inbox(token), data)
    if obj["base"] and obj["base"] == receipt(destination(obj, token)):
        prior = json.loads(inbox(obj["base"]).read_bytes())
        if prior["summary"] == obj["summary"] and prior["commit"] == obj["commit"]:
            accept(obj["base"])
            return

    def confirm():
        require(query(peer, "claim", selection, token) == token, "Missing receipt.")

    accept(token, confirm)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["find", "pull", "serve", "tasks", "preview", "send", "receive", "list", "show", "accept"])
    cli.add_argument("token", nargs="?", default="")
    cli.add_argument("--peer", help="SSH alias from the local handoff-peers file")
    args = cli.parse_args()
    if args.action == "serve":
        serve()
    elif args.action == "find":
        print(json.dumps(query(args.peer, "find"), ensure_ascii=False, indent=2))
    elif args.action == "pull":
        pull(args.peer, args.token)
    elif args.action == "tasks":
        root = workspace("0" * 32).parent
        for folder in sorted(root.glob("*")):
            if not re.fullmatch("[a-f0-9]{32}", folder.name):
                continue
            path = workspace(folder.name) / "CONTEXT.md"
            if path.is_file():
                try:
                    describe(folder.name, fields(path.read_text()))
                except (KeyError, ValueError, SystemExit):
                    print(folder.name, "Invalid summary. Review locally.")
    elif args.action == "receive":
        data = sys.stdin.buffer.read(20001)
        require(len(data) <= 20000 and digest(data) == args.token, "Invalid transfer.")
        write(inbox(args.token), data)
        print(args.token)
    elif args.action == "list":
        current = project()
        for p in STORE.glob("?" * 64):
            obj = json.loads(p.read_bytes())
            if obj["project"] == current:
                current_head = receipt(destination(obj, p.name))
                status = ("superseded" if superseded(obj, p.name) else
                          "current" if current_head == p.name else
                          "candidate" if current_head == obj["base"] else "review")
                describe(obj["task"], obj["summary"], digest=p.name, commit=obj["commit"][:12],
                         status=status)
    elif args.action == "show":
        obj = json.loads(inbox(args.token).read_bytes())
        require(obj["project"] == project(), "Different Git project.")
        print(json.dumps(obj, indent=2, ensure_ascii=False))
    elif args.action == "accept":
        accept(args.token)
    else:
        key = os.getenv("CTX_TASK_ID", "")
        folder = workspace(key)
        guard = lock(key)
        obj = packet(key, folder)
        data = encode(obj)
        token = digest(data)
        if args.action == "preview":
            print(json.dumps(obj, indent=2, ensure_ascii=False), token, sep="\n")
            return
        require(args.peer and token == args.token, "Select peer and preview the exact snapshot first.")
        peer_name(args.peer)
        require(not obj["dirty"], "Commit or reconcile local code before handoff.")
        if obj["base"]:
            previous = json.loads(inbox(obj["base"]).read_bytes())
            if all(obj[k] == previous[k] for k in ("summary", "commit", "project")):
                print("Unchanged:", obj["base"])
                return
        write(inbox(token), data)
        ack = subprocess.check_output(["ssh", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
              args.peer, "/usr/bin/python3 -I ~/.agents/bin/handoff.py receive " + token],
              input=data, timeout=12)
        require(ack.strip() == token.encode(), "No receipt. Retry the same snapshot.")
        write(folder / ".handoff", token.encode())
        print("Delivered for review:", token)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from None
