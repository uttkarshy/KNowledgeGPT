"""Synchronize an encrypted backup fixture with the real deletion test."""
import os
import subprocess
import sys

assert __debug__ and os.environ["GITHUB_ACTIONS"] == "true" and os.environ["COMPOSE_PROJECT_NAME"] == "kg-audit"
assert sys.argv[1:] in ([], ["indexed"])
args = ["host_probe.py"]
if sys.argv[1:]:
    assert os.environ["PDF"] in ("text", "scan")
    args = ["gemini_acceptance.py", os.environ["PDF"]]
args[0] = "/opt/knowledgegpt-scripts/" + args[0]
proc = subprocess.Popen(
    ["docker", "compose", "exec", "-T", "backend", "python", "-u", *args],
    stdout=subprocess.PIPE, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
)
restored = False
for line in proc.stdout:
    if line.strip() == "RESTORE_READY":
        subprocess.run([sys.executable, "deploy/host-check/restore.py", *sys.argv[1:]], check=True, stderr=subprocess.DEVNULL)
        proc.stdin.write("restored\n")
        proc.stdin.flush()
        restored = True
    elif line.startswith(("PASS ", "FAIL ", "HTTPS ")):
        print(line.strip(), flush=True)
assert proc.wait() == 0 and restored
