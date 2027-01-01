"""Exercise the Terraform workflow with a fake CLI, without AWS credentials."""
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


def load(name):
    return yaml.load(Path(f".github/workflows/terraform-{name}.yaml").read_text(),
                     Loader=yaml.BaseLoader)


class PrivatePlan(unittest.TestCase):
    def test_default_is_preview(self):
        for name in ("dev", "prod", "run"):
            flow = load(name)
            trigger = "workflow_call" if name == "run" else "workflow_dispatch"
            option = flow["on"][trigger]["inputs"]["plan_only"]
            self.assertEqual((option["type"], option["default"]), ("boolean", "true"))
            if name != "run":
                self.assertEqual(flow["jobs"]["deploy"]["with"]["plan_only"],
                                 "${{ inputs.plan_only }}")

    def test_no_upload_or_mutable_actions(self):
        for step in load("run")["jobs"]["terraform"]["steps"]:
            if "uses" in step:
                self.assertNotIn("upload-artifact", step["uses"])
                self.assertRegex(step["uses"], r"@[a-f0-9]{40}$")

    def test_plan_lifetime(self):
        steps = load("run")["jobs"]["terraform"]["steps"]
        step = next(s for s in steps if "terraform plan " in s.get("run", ""))
        self.assertEqual(step.get("env", {}).get("PLAN_ONLY"), "${{ inputs.plan_only }}")
        for preview, failure, expected in [
            ("true", "", ["plan"]), ("false", "", ["plan", "apply"]),
            ("", "", ["plan"]), ("false", "plan", ["plan"]),
            ("false", "apply", ["plan", "apply"]),
        ]:
            with self.subTest(preview=preview, failure=failure), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                cli = root / "terraform"
                cli.write_text('''#!/bin/bash
echo "$1" >> calls
if [[ $1 == plan ]]; then
  for arg in "$@"; do
    if [[ $arg == -out=* ]]; then echo planned > "${arg#-out=}"; fi
  done
elif [[ $1 == apply ]]; then
  grep -qx planned "${!#}" || exit 2
fi
if [[ $1 == "$FAIL" ]]; then exit 3; fi
''')
                cli.chmod(0o700)
                result = subprocess.run(["bash", "-eo", "pipefail", "-c", step["run"]],
                                        cwd=d, env={"RUNNER_TEMP": d, "PLAN_ONLY": preview,
                                                    "FAIL": failure, "PATH": f"{d}:/usr/bin:/bin"})
                self.assertEqual(result.returncode, 3 if failure else 0)
                self.assertEqual((root / "calls").read_text().splitlines(), expected)
                self.assertEqual({p.name for p in root.iterdir()}, {"terraform", "calls"})


if __name__ == "__main__":
    unittest.main()
