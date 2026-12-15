"""Supervise only the ephemeral acceptance process, outside its shared cgroup."""
from pathlib import Path
import os
import signal
import subprocess
import sys
import time

GROUP = Path("/sys/fs/cgroup/kgaudit.slice")


def counters(name):
    return dict(line.split() for line in (GROUP / name).read_text().splitlines())


def healthy():
    events = counters("memory.events")
    if any(events[field] != "0" for field in ("oom", "oom_kill", "oom_group_kill")):
        raise RuntimeError("OOM")
    ram = {"3G": 3, "6G": 6}[os.environ["RAM"]]
    if int((GROUP / "memory.max").read_text()) != ram * 1024**3 or int((GROUP / "memory.swap.max").read_text()):
        raise RuntimeError("wrong memory limit")


def run():
    healthy()
    start = time.monotonic_ns()
    initial = int(counters("cpu.stat")["usage_usec"])
    child = subprocess.Popen(
        ["/usr/bin/python3", "-u", "deploy/host-check/offline.py", "indexed"],
        start_new_session=True,
    )
    try:
        while child.poll() is None:
            healthy()
            time.sleep(0.1)
        healthy()
        return child.returncode
    finally:
        if child.poll() is None:
            # Stop the host-side test and its Docker client if telemetry fails.
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()
        elapsed = (time.monotonic_ns() - start) / 1e9
        cpu = (int(counters("cpu.stat")["usage_usec"]) - initial) / 1e6
        if cpu < 0 or elapsed <= 0:
            raise RuntimeError("invalid CPU counters")
        print(f"METRIC cpu_seconds={cpu:.3f} elapsed={elapsed:.3f} average_cores={cpu/elapsed:.3f}")


if __name__ == "__main__":
    try:
        if os.environ["GITHUB_ACTIONS"] != "true" or os.environ["COMPOSE_PROJECT_NAME"] != "kg-audit":
            raise RuntimeError()
        if sys.argv[1:] == ["preflight"]:
            healthy()
        elif sys.argv[1:] == ["run"]:
            sys.exit(run())
        else:
            raise RuntimeError()
    except Exception:
        sys.exit("STOP acceptance cgroup, telemetry or process failure")
