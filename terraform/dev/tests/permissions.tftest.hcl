mock_provider "aws" {
  mock_data "aws_caller_identity" {
    defaults = { account_id = "123456789012" }
  }
}

mock_provider "aws" {
  alias = "virginia"
  mock_resource "aws_acm_certificate" {
    defaults = { domain_validation_options = [], arn = "arn:aws:acm:us-east-1:123456789012:certificate/abc" }
  }
}

mock_provider "tls" {
  mock_data "tls_certificate" {
    defaults = { certificates = [{ sha1_fingerprint = "0123456789012345678901234567890123456789" }] }
  }
}

run "certificate" {
  plan_options {
    target = [aws_acm_certificate.subdomain]
  }
}

override_module {
  target = module.s3_cloudfront
  outputs = {
    cloudfront_domain_name                = "mock.cloudfront.net"
    cloudfront_hosted_zone_id             = "ZMOCK"
    cloudfront_arn                        = "arn:aws:cloudfront::123456789012:distribution/site"
    cloudfront_origin_access_control_id   = "oac-site"
    cloudfront_response_headers_policy_id = "headers-site"
  }
}

override_module {
  target = module.cdn_s3_cloudfront
  outputs = {
    cloudfront_domain_name                = "mock.cloudfront.net"
    cloudfront_hosted_zone_id             = "ZMOCK"
    cloudfront_arn                        = "arn:aws:cloudfront::123456789012:distribution/cdn"
    cloudfront_origin_access_control_id   = "oac-cdn"
    cloudfront_response_headers_policy_id = "headers-cdn"
  }
}

run "permissions" {}
