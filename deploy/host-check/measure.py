"""Sample simultaneous cgroup v2 usage, including boot. Do not add individual peaks."""
from pathlib import Path
import signal
import shutil
import subprocess
import time

mib = 1024 ** 2
running = True


def finish(*_):
    global running
    running = False


signal.signal(signal.SIGINT, finish)
signal.signal(signal.SIGTERM, finish)
peak = [0] * 5
names = {}
samples = 0
start = shutil.disk_usage("/").used
while running:
    if samples % 4 == 0:
        result = subprocess.check_output([
            "docker", "ps", "--no-trunc", "--filter", "label=com.docker.compose.project=kg-audit",
            "--format", "{{.ID}} {{.Names}}"], text=True)
        names = {row.split()[0]: row.split()[1] for row in result.splitlines()}
    current = working = 0
    for cid in names:
        group = Path("/sys/fs/cgroup/kgaudit.slice") / f"docker-{cid}.scope"
        if not group.exists():
            group = Path("/sys/fs/cgroup/docker") / cid
        try:
            total = int((group / "memory.current").read_text())
            stats = dict(row.split() for row in (group / "memory.stat").read_text().splitlines())
            current += total
            working += max(0, total - int(stats["inactive_file"]))
        except FileNotFoundError:
            continue
    info = {line.split(":")[0]: int(line.split()[1]) * 1024
            for line in Path("/proc/meminfo").read_text().splitlines()}
    values = [current, working, info["MemTotal"] - info["MemAvailable"],
              info["SwapTotal"] - info["SwapFree"], shutil.disk_usage("/").used - start]
    peak = list(map(max, values, peak))
    samples += 1
    time.sleep(0.5)
print("METRIC sampled MiB max [all cgroups, less inactive files, whole runner used,"
      " host swap, disk growth after build]", [round(v / mib) for v in peak],
      "samples", samples, "runner MiB", info["MemTotal"] // mib)
assert peak[0], "No cgroup readings"
