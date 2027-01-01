"""Summarize CloudTrail changes from stdin without printing raw event data."""
from collections import Counter
import json
import sys

WATCH = {
    "AssumeRoleWithWebIdentity", "UpdateAssumeRolePolicy", "AttachRolePolicy",
    "DetachRolePolicy", "PutRolePolicy", "DeleteRolePolicy", "DeleteRole",
    "UpdateOpenIDConnectProviderThumbprint", "DeleteOpenIDConnectProvider",
    "PutBucketPolicy", "DeleteBucketPolicy", "PutBucketPublicAccessBlock",
    "DeleteBucketPublicAccessBlock", "PutBucketVersioning", "UpdateDistribution",
    "DeleteDistribution", "UpdateResponseHeadersPolicy", "ChangeResourceRecordSets",
    "StopLogging", "DeleteTrail", "UpdateTrail",
}


def summarize(data):
    if not isinstance(data, dict) or (set(data) & {"Records", "Events"}) not in (
        {"Records"}, {"Events"}
    ):
        raise ValueError
    records = data.get("Records", data.get("Events"))
    if not isinstance(records, list) or data.get("NextToken"):
        raise ValueError
    counts = Counter()
    for record in records:
        if "Events" in data:
            record = json.loads(record["CloudTrailEvent"])
        name = record["eventName"]
        if not isinstance(name, str) or not name:
            raise ValueError
        if name in WATCH:
            counts[name] += 1
        if str(record.get("errorCode", "")).startswith(
            ("AccessDenied", "UnauthorizedOperation", "Client.UnauthorizedOperation")
        ):
            counts["denied"] += 1
    return counts


if __name__ == "__main__":
    try:
        summary = summarize(json.load(sys.stdin))
    except (ValueError, TypeError, KeyError):
        sys.exit(2)
    print(json.dumps(summary, sort_keys=True))
    sys.exit(1 if summary else 0)
