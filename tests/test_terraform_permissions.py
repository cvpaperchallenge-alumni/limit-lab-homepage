"""Inspect the policies Terraform actually renders with mock AWS and TLS providers."""
import json
import subprocess
import unittest


def mocked_resources(environment):
    result = subprocess.run(
        ["terraform", f"-chdir=terraform/{environment}", "test",
         "-filter=tests/permissions.tftest.hcl", "-verbose", "-json"],
        capture_output=True, text=True
    )
    events = [json.loads(line) for line in result.stdout.splitlines()]
    if result.returncode:
        raise RuntimeError([e["diagnostic"]["summary"] for e in events if "diagnostic" in e])
    state = [e["test_state"] for e in events if e["type"] == "test_state"][-1]
    return state["root_module"]


class TerraformPermissions(unittest.TestCase):
    def test_content_bucket_resources(self):
        graph = subprocess.check_output(
            ["terraform", "-chdir=terraform/modules/s3_cloudfront", "graph"], text=True
        )
        self.assertIn("aws_s3_bucket.cloudfront_origin", graph)
        self.assertIn("aws_s3_bucket_public_access_block.", graph)
        self.assertNotIn("aws_s3_bucket_versioning.", graph)

    def test_roles(self):
        for env in ("dev", "prod"):
            with self.subTest(environment=env):
                root = mocked_resources(env)
                resources = root["resources"]
                role = next(r["values"]["name"] for r in resources
                            if r["address"] == "aws_iam_role.terraform_actions")
                grants = [r for r in resources if r["values"].get("role") == role]
                self.assertEqual([r["type"] for r in grants], ["aws_iam_role_policy"])
                policy = grants[0]["values"]["policy"]
                self.assertLessEqual(len(policy), 10240)
                permissions = {}
                for statement in json.loads(policy)["Statement"]:
                    self.assertEqual(statement["Effect"], "Allow")
                    for action in statement["Action"]:
                        service, operation = action.split(":")
                        self.assertNotIn("*", operation)
                        self.assertIn(service, {"iam", "s3", "acm", "cloudfront", "route53", "dynamodb"})
                        if service in {"iam", "acm"} or any(
                            "*" in arn for arn in statement["Resource"]
                        ):
                            self.assertTrue(operation.startswith(("Get", "List", "Describe")), action)
                        permissions.setdefault(action, set()).update(statement["Resource"])
                self.assertEqual(permissions["s3:PutObject"], {
                    f"arn:aws:s3:::{env}-limitlab-webpage-state/{env}/terraform.tfstate"
                })
                self.assertNotIn("s3:DeleteObject", permissions)
                self.assertNotIn("s3:PutBucketVersioning", permissions)
                self.assertEqual(permissions["s3:PutBucketPublicAccessBlock"], {
                    f"arn:aws:s3:::{env}-limitlab-webpage-{part}cloudfront-origin"
                    for part in ("", "cdn-")
                })
                self.assertEqual(permissions["dynamodb:PutItem"], {
                    f"arn:aws:dynamodb:ap-northeast-1:123456789012:table/{env}-limitlab-webpage-state-lock"
                })
                arns = permissions["cloudfront:UpdateDistribution"]
                prefix = "arn:aws:cloudfront::123456789012:"
                function = {prefix + f"function/{env}-limitlab-webpage-cloudfront-origin-index"}
                for action in ("cloudfront:DescribeFunction", "cloudfront:GetFunction"):
                    self.assertEqual(permissions.get(action), function)
                self.assertNotIn("cloudfront:PublishFunction", permissions)
                sites = {prefix + "distribution/" + name for name in ("site", "cdn")}
                headers = {prefix + "response-headers-policy/headers-" + name for name in ("site", "cdn")}
                controls = permissions["cloudfront:GetOriginAccessControl"]
                if controls == {prefix + "origin-access-control/*"}:
                    self.assertEqual(arns, sites)
                else:
                    self.assertEqual(controls, {prefix + "origin-access-control/oac-" + name
                                                for name in ("site", "cdn")})
                    self.assertEqual(arns, sites | headers)
                self.assertEqual(permissions["cloudfront:UpdateResponseHeadersPolicy"], arns)
                zone = next(r["values"]["zone_id"] for r in resources
                            if r["type"] == "aws_route53_zone")
                self.assertEqual(permissions["route53:ChangeResourceRecordSets"],
                                 {"arn:aws:route53:::hostedzone/" + zone})


if __name__ == "__main__":
    unittest.main()
