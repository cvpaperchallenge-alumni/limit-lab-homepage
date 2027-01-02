"""Check the DNS records Terraform renders without connecting to AWS."""
import unittest

from test_terraform_permissions import mocked_resources


class WorkshopDomains(unittest.TestCase):
    def test_cvpr_2027(self):
        resources = mocked_resources("prod")["resources"]
        zone = next(r["values"]["zone_id"] for r in resources
                    if r["address"] == "data.aws_route53_zone.host_domain")
        records = [r["values"] for r in resources if r["type"] == "aws_route53_record"]
        for workshop in ("vgi", "pearl"):
            with self.subTest(workshop=workshop):
                name = f"cvpr2027-{workshop}-workshop.limitlab.xyz"
                matches = [r for r in records if r["name"].rstrip(".") == name]
                self.assertEqual(len(matches), 1, name)
                record = matches[0]
                self.assertEqual(record["zone_id"], zone)
                self.assertEqual(record["type"], "CNAME")
                self.assertEqual(record["ttl"], 300)
                self.assertEqual([v.rstrip(".") for v in record["records"]],
                                 ["cvpaperchallenge.github.io"])


if __name__ == "__main__":
    unittest.main()
