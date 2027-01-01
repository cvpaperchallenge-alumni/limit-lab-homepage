"""Test the manual AWS identity check with a local fake AWS CLI."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


class IdentityCheck(unittest.TestCase):
    def test_manual_identity_check(self):
        path = Path(".github/workflows/check-aws-identity.yaml")
        self.assertTrue(path.exists(), "No standalone AWS identity check")
        flow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(list(flow["on"]), ["workflow_dispatch"])
        self.assertEqual(flow["permissions"], {"id-token": "write"})
        self.assertEqual(list(flow["jobs"]), ["verify"])
        job = flow["jobs"]["verify"]
        self.assertEqual(job["if"], "github.ref == 'refs/heads/develop' || github.ref == 'refs/heads/main'")
        self.assertEqual(job["environment"], "${{ github.ref == 'refs/heads/develop' && matrix.dev || matrix.prod }}")
        roles = job["strategy"]["matrix"]["include"]
        self.assertEqual(len(roles), 2)
        self.assertEqual({r["role"] for r in roles}, {"github-actions-role", "terraform-deploy-role"})
        self.assertEqual(len(job["steps"]), 2)
        login, check = job["steps"]
        self.assertRegex(login["uses"], r"^aws-actions/configure-aws-credentials@[a-f0-9]{40}$")
        options = login["with"]
        self.assertEqual(options["role-to-assume"], "${{ secrets[github.ref == 'refs/heads/develop' && matrix.dev_secret || matrix.prod_secret] }}")
        self.assertEqual(json.loads(options["inline-session-policy"])["Statement"], [
            {"Effect": "Allow", "Action": "sts:GetCallerIdentity", "Resource": "*"}
        ])
        self.assertEqual(check["env"]["EXPECTED_ARN"], options["role-to-assume"])
        self.assertEqual(check["env"]["ROLE_NAME"], "${{ matrix.role }}")
        for row in roles:
            site = row["role"] == "github-actions-role"
            for env in ("dev", "prod"):
                self.assertEqual(row[env], ("site-" if site else "terraform-") + env)
                suffix = "_DEPLOY_ROLE_ARN" if site else "_TERRAFORM_ROLE_ARN"
                self.assertEqual(row[env + "_secret"], env.upper() + suffix)
            self.check_cli(check["run"], row["role"])

    def check_cli(self, script, role):
        with tempfile.TemporaryDirectory() as tmp:
            cli = Path(tmp, "aws")
            cli.write_text("""#!/bin/sh
[ "$*" = 'sts get-caller-identity --query Arn --output text' ] || exit 9
echo "$IDENTITY"
exit "$STATUS"
""")
            cli.chmod(0o700)
            account = "123456789012"
            identity = f"arn:aws:sts::{account}:assumed-role/{role}/test"
            for actual, status, success in [
                (identity, 0, True), (identity, 1, False),
                (identity.replace(account, "000000000000"), 0, False),
                (identity.replace(role, "other"), 0, False), ("", 0, False),
            ]:
                result = subprocess.run(
                    ["/bin/bash", "-eo", "pipefail", "-c", script], capture_output=True, text=True,
                    env={"PATH": tmp, "ROLE_NAME": role, "IDENTITY": actual, "STATUS": str(status),
                         "EXPECTED_ARN": f"arn:aws:iam::{account}:role/{role}"},
                )
                self.assertEqual(result.returncode == 0, success, (role, actual, status, result.stdout, result.stderr))
                self.assertNotIn(account, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
