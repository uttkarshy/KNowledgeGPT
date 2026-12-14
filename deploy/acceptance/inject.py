"""The only host script receiving the step-scoped key. No dependencies or subprocess inheritance."""
import os
import subprocess
import sys


def inject():
    value = os.environ.pop("KG_RELAY_INPUT", "")
    if not 24 <= len(value) <= 1024:
        return 1
    if os.getenv("GITHUB_REPOSITORY") != "uttkarshy/KNowledgeGPT" or os.getenv("RUNNER_DEBUG"):
        return 1
    if os.getenv("GITHUB_EVENT_NAME") == "push":
        if value != "offline.fixture-no-provider-secret":
            return 1
    elif (os.getenv("GITHUB_EVENT_NAME") != "workflow_dispatch"
          or os.getenv("GITHUB_REF") != "refs/heads/main"
          or os.getenv("GITHUB_RUN_ATTEMPT") != "1"):
        return 1
    return subprocess.run(
        ["/usr/bin/docker", "exec", "-i", "kg-acceptance-gate",
         "python", "-I", "-S", "-B", "/gate.py", "inject"],
        env={"PATH": "/usr/bin:/bin"}, input=value.encode("ascii"),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20,
    ).returncode


try:
    sys.exit(inject())
except Exception:
    sys.exit(1)
