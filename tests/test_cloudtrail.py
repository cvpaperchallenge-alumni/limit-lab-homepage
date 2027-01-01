import json
import subprocess
import sys
import unittest


def review(events):
    return subprocess.run(
        [sys.executable, "scripts/review_cloudtrail.py"],
        input=json.dumps(events), capture_output=True, text=True,
    )


class CloudTrailReview(unittest.TestCase):
    def test_counts_without_disclosing_payloads(self):
        events = [
            {"eventName": "UpdateAssumeRolePolicy", "userIdentity": {"arn": "private"}},
            {"eventName": "GetRole", "errorCode": "AccessDenied"},
            {"eventName": "GetRole"},
            {"eventName": "UpdateDistribution"},
            {"eventName": "ChangeResourceRecordSets"},
            {"eventName": "PutBucketPolicy"},
            {"eventName": "AssumeRoleWithWebIdentity"},
        ]
        result = review({"Records": events})
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), {
            "UpdateAssumeRolePolicy": 1, "denied": 1, "UpdateDistribution": 1,
            "ChangeResourceRecordSets": 1, "PutBucketPolicy": 1, "AssumeRoleWithWebIdentity": 1,
        })
        self.assertEqual(result.stderr, "")

    def test_lookup_events(self):
        result = review({"Events": [{"CloudTrailEvent": json.dumps({"eventName": "ListRoles"})}]})
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {})

    def test_reject_unknown_format(self):
        for data in ({}, {"Records": [{}]}, {"Events": [{"CloudTrailEvent": "private"}]}):
            result = review(data)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("private", result.stderr)


if __name__ == "__main__":
    unittest.main()
