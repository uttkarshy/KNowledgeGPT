"""Put only this ephemeral project into a shared two-core, finite cgroup."""
from pathlib import Path
import os
import json
import subprocess

assert os.environ["GITHUB_ACTIONS"] == "true"
assert os.environ["COMPOSE_PROJECT_NAME"] == "kg-audit"
names = subprocess.check_output(["docker", "compose", "config", "--services"], text=True).split()
path = Path(os.environ["RUNNER_TEMP"]) / "limits.json"
path.write_text(json.dumps({"services": {name: {"cgroup_parent": "kgaudit.slice", "logging": {"driver": "none"}} for name in names}}))
with open(os.environ["GITHUB_ENV"], "a") as f:
    print("COMPOSE_FILE=" + os.environ["COMPOSE_FILE"] + ":" + str(path), file=f)
