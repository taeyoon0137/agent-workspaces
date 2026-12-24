#!/usr/bin/env python3
"""Observe a read-only status probe. Never launch or terminate the underlying job."""
import argparse
import json
import math
import os
import signal
import subprocess
import sys
import time


def seconds(value):
    n = float(value)
    if not math.isfinite(n) or n <= 0:
        raise argparse.ArgumentTypeError("expected a finite positive duration")
    return n


def probe(command, timeout):
    # Isolate only our short-lived probe, including any children holding its pipe.
    with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, start_new_session=True) as child:
        try:
            data, _ = child.communicate(timeout=timeout)
        except BaseException:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            raise
        if child.returncode:
            raise ValueError("probe failed")
        event = json.loads(data)
        if not isinstance(event, dict):
            raise ValueError("invalid event")
        return event


def observe(command, idle, interval, limit):
    high = None
    deadline = time.monotonic() + idle
    delay = 0.05
    while True:
        left = deadline - time.monotonic()
        if left <= 0:
            return "unconfirmed", 2
        try:
            event = probe(command, min(left, limit))
            status = event.get("state")
            if status == "needs-input":
                return status, 3
            if status in ("done", "failed", "cancelled"):
                return status, 0 if status == "done" else 1
            if status not in ("running", "unknown"):
                raise ValueError("unrecognized event")
            count = event.get("completed")
            if count is not None and (type(count) is not int or count < 0):
                raise ValueError("invalid milestone")
            if status == "running" and count is not None and (high is None or count > high):
                if high is not None:
                    deadline = time.monotonic() + idle
                high = count
                delay = 0.05
        except subprocess.TimeoutExpired:
            return ("unconfirmed" if left <= limit else "probe-unavailable"), 2
        except (ValueError, OSError):
            return "probe-unavailable", 2
        time.sleep(max(0, min(delay, interval, deadline - time.monotonic())))
        delay = min(interval, delay * 2)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--idle", type=seconds, required=True, help="seconds without a new completed milestone")
    cli.add_argument("--interval", type=seconds, default=2, help="maximum polling interval")
    cli.add_argument("--probe-limit", type=seconds, default=5)
    cli.add_argument("command", nargs=argparse.REMAINDER)
    args = cli.parse_args()
    cmd = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not cmd:
        cli.error("specify a read-only status command after --")
    state, code = observe(cmd, args.idle, min(args.interval, args.idle / 2, 120), min(args.probe_limit, 120))
    print(state)
    return code


if __name__ == "__main__":
    sys.exit(main())
