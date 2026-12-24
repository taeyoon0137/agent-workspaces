#!/usr/bin/env python3
"""Opt-in per-user macOS fast-forward updates for an approved main checkout."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LABEL = "local.agent-workspaces.refresh"
PLIST = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
STATE = Path.home() / ".local/state/agent-workspaces/refresh.json"
os.umask(0o077)


def git(*args):
    return subprocess.check_output(
        ["/usr/bin/git", "-C", ROOT, *args], text=True, timeout=40,
        env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never",
                 GIT_SSH_COMMAND="ssh -oBatchMode=yes -oStrictHostKeyChecking=yes"),
        stderr=subprocess.DEVNULL).strip()


def clean():
    return git("branch", "--show-current") == "main" and not git("status", "--porcelain")


def refresh(origin):
    if git("remote", "get-url", "origin") != origin:
        return "origin changed"
    if not clean():
        return "local changes or other branch"
    git("fetch", "--no-tags", "--no-recurse-submodules", "origin",
        "refs/heads/main:refs/remotes/origin/main")
    target = git("rev-parse", "refs/remotes/origin/main")
    if target == git("rev-parse", "HEAD"):
        return "current"
    if git("merge-base", "HEAD", target) != git("rev-parse", "HEAD"):
        return "unpushed or divergent commits"
    if not clean():
        return "checkout changed during fetch"
    git("merge", "--ff-only", "--no-overwrite-ignore", "--no-edit", target)
    return "updated"


def install():
    origin = git("remote", "get-url", "origin")
    if not origin.startswith("https://github.com/") or "@" in origin or not clean():
        raise SystemExit("Expected a clean main checkout with a GitHub HTTPS origin.")
    job = dict(Label=LABEL, ProgramArguments=["/usr/bin/python3", "-I", str(Path(__file__).resolve()),
               "--origin", origin], RunAtLoad=True, StartInterval=3600, ProcessType="Background",
               EnvironmentVariables={"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"})
    data = plistlib.dumps(job)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    if PLIST.exists():
        if PLIST.read_bytes() != data:
            raise SystemExit("Different job already exists. Review before replacing it.")
    else:
        with PLIST.open("xb") as f:
            f.write(data)
    domain = "gui/" + str(os.getuid())
    if subprocess.run(["launchctl", "print", domain + "/" + LABEL],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        subprocess.run(["launchctl", "bootstrap", domain, PLIST], check=True)
    print(PLIST)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--install", action="store_true")
    mode.add_argument("--origin")
    args = cli.parse_args()
    if args.install:
        install()
    else:
        result = {"time": datetime.now(timezone.utc).isoformat()}
        try:
            result["status"] = refresh(args.origin)
            result["head"] = git("rev-parse", "HEAD")
        except (OSError, subprocess.SubprocessError) as error:
            result["status"] = type(error).__name__
        STATE.parent.mkdir(parents=True, exist_ok=True)
        temp = STATE.with_suffix(".tmp")
        temp.write_text(json.dumps(result) + "\n")
        temp.replace(STATE)
        sys.exit(0 if result["status"] in ("current", "updated") else 1)
