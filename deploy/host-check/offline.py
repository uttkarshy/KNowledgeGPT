"""Synchronize the unindexed backup fixture with the real deletion test."""
import subprocess
import sys

proc = subprocess.Popen(
    ["docker", "compose", "exec", "-T", "backend", "python", "-u", "/opt/knowledgegpt-scripts/host_probe.py"],
    stdout=subprocess.PIPE, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
)
restored = False
for line in proc.stdout:
    if line.strip() == "RESTORE_READY":
        subprocess.run([sys.executable, "deploy/host-check/restore.py"], check=True, stderr=subprocess.DEVNULL)
        proc.stdin.write("restored\n")
        proc.stdin.flush()
        restored = True
    elif line.startswith(("PASS ", "FAIL fixture", "HTTPS ")):
        print(line.strip(), flush=True)
assert proc.wait() == 0 and restored
