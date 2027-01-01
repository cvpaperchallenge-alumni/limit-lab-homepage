"""Run from the project root with PyYAML installed."""
from pathlib import Path
import unittest

import yaml


def workflow(name):
    with open(Path(".github/workflows", name + ".yaml")) as stream:
        return yaml.safe_load(stream)


class DeploymentTests(unittest.TestCase):
    def test_unprivileged_builds(self):
        self.assertEqual(workflow("ci").get("permissions"), {"contents": "read"})
        jobs = workflow("site-deploy-run")["jobs"]
        self.assertEqual(jobs["build"]["permissions"], {"contents": "read"})
        self.assertEqual(jobs["deploy"]["permissions"]["id-token"], "write")
        self.assertEqual(jobs["deploy"]["environment"], "site-${{ inputs.environment }}")

    def test_deployment_branches(self):
        for env, branch in (("dev", "develop"), ("prod", "main")):
            for prefix in ("site-deploy", "terraform"):
                job = workflow(f"{prefix}-{env}")["jobs"]["deploy"]
                self.assertEqual(job.get("if"), f"github.ref == 'refs/heads/{branch}'")
                self.assertEqual(job["with"]["environment"], env if prefix == "site-deploy" else f"terraform-{env}")
                self.assertNotIn("write", [job["permissions"].get("actions")])

    def test_site_actions_are_immutable(self):
        for name in ("ci", "site-deploy-run"):
            for job in workflow(name)["jobs"].values():
                for step in job["steps"]:
                    if "uses" in step:
                        self.assertRegex(step["uses"], r"@[0-9a-f]{40}$")
                    if step.get("uses", "").startswith("actions/checkout@"):
                        self.assertIs(step.get("with", {}).get("persist-credentials"), False)


if __name__ == "__main__":
    unittest.main()
