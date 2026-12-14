"""Offline structural checks for the reviewed registration file. Requires PyYAML locally."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import yaml


ROOT = Path(__file__).resolve().parents[3]
WORKFLOWS = ROOT / ".github/workflows"
MANUAL = (WORKFLOWS / "gemini-acceptance.yml").read_text()
WORKFLOW = yaml.load(MANUAL, Loader=yaml.BaseLoader)
LIVE = WORKFLOW["jobs"]["live"]
CHECK = WORKFLOW["jobs"]["policy"]["steps"][0]["run"]
REPO = "https://api.github.com/repos/uttkarshy/KNowledgeGPT/"
ENV = "environments/gemini-acceptance"


class Policy(unittest.TestCase):
    def setUp(self):
        self.responses = {
            "actions/workflows/deploy.yml": {"state": "disabled_manually"},
            "branches/main": {"commit": {"sha": "reviewed"}},
            ENV: {
                "deployment_branch_policy": {"custom_branch_policies": True, "protected_branches": False},
                "can_admins_bypass": False,
                "protection_rules": [{"type": "required_reviewers", "reviewers": [{"id": 123}]}],
            },
            ENV + "/deployment-branch-policies": {
                "total_count": 1, "branch_policies": [{"name": "main", "type": "branch"}]},
        }

    def evaluate(self):
        def fake(url, timeout):
            self.assertTrue(url.startswith(REPO))
            value = self.responses[url[len(REPO):]]
            result = SimpleNamespace(url=url, status=200, read=lambda: json.dumps(value))
            from contextlib import nullcontext
            return nullcontext(result)
        with patch.dict(os.environ, {"GITHUB_SHA": "reviewed"}, clear=True), \
             patch("urllib.request.urlopen", fake), patch("builtins.print"):
            exec(compile(CHECK, "policy", "exec"), {})

    def test_expected_rules_allow(self):
        self.evaluate()

    def test_unsafe_rules_stop_before_environment(self):
        for path, change in [
            ("actions/workflows/deploy.yml", {"state": "active"}),
            ("branches/main", {"commit": {"sha": "newer"}}),
            (ENV, {"can_admins_bypass": True}), (ENV, {"protection_rules": []}),
            (ENV, {"deployment_branch_policy": {"custom_branch_policies": False, "protected_branches": True}}),
            (ENV + "/deployment-branch-policies", {"total_count": 2}),
            (ENV + "/deployment-branch-policies", {"branch_policies": [{"name": "main", "type": "tag"}]}),
            (ENV + "/deployment-branch-policies", {"branch_policies": [{"name": "dev", "type": "branch"}]}),
        ]:
            with self.subTest(path=path, change=change), patch.dict(self.responses[path], change), \
                 self.assertRaises(SystemExit):
                self.evaluate()

    def test_only_one_manual_secret(self):
        self.assertEqual(list(WORKFLOW["on"]), ["workflow_dispatch"])
        self.assertFalse(WORKFLOW["permissions"])
        self.assertEqual(LIVE["needs"], "policy")
        self.assertEqual(LIVE["environment"], "gemini-acceptance")
        self.assertEqual(MANUAL.count("secrets."), 1)
        self.assertEqual(MANUAL.count("secrets.GOOGLE_GEMINI_API_KEY"), 1)
        for other in ("fixture", "simulate"):
            body = (WORKFLOWS / (other + "-acceptance.yml")).read_text()
            self.assertNotIn("secrets.", body)
            self.assertNotIn("environment:", body)
        for name in ("gate", "inject"):
            path = f"deploy/acceptance/{name}.py"
            self.assertIn(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() + "  " + path, MANUAL)

    def test_synthetic_input_only_on_stdin(self):
        fake = "offline.fixture-no-provider-secret"
        env = {"GITHUB_REPOSITORY": "uttkarshy/KNowledgeGPT", "GITHUB_EVENT_NAME": "workflow_dispatch",
               "GITHUB_REF": "refs/heads/main", "GITHUB_RUN_ATTEMPT": "1", "KG_RELAY_INPUT": fake}
        with patch.dict(os.environ, env, clear=True), patch.object(subprocess, "run") as call:
            call.return_value.returncode = 0
            with self.assertRaises(SystemExit) as result:
                runpy.run_path(str(ROOT / "deploy/acceptance/inject.py"), run_name="__main__")
            self.assertEqual(result.exception.code, 0)
            self.assertNotIn("KG_RELAY_INPUT", os.environ)
            self.assertEqual(call.call_count, 1)
            self.assertNotIn(fake, " ".join(call.call_args.args[0]))
            self.assertEqual(call.call_args.kwargs["input"], fake.encode())
            self.assertEqual(list(call.call_args.kwargs["env"]), ["PATH"])


if __name__ == "__main__":
    unittest.main()
