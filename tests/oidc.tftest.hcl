mock_provider "aws" {
  mock_resource "aws_iam_openid_connect_provider" {
    defaults = { arn = "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com" }
  }
}
mock_provider "tls" {
  mock_data "tls_certificate" {
    defaults = { certificates = [{ sha1_fingerprint = "0000000000000000000000000000000000000000" }] }
  }
}

run "only_the_intended_environment_can_assume_each_role" {

  assert {
    condition = alltrue([for name, policy in {
      site      = aws_iam_role.github_actions.assume_role_policy
      terraform = aws_iam_role.terraform_actions.assume_role_policy
      } : length(jsondecode(policy).Statement) == 1 && jsondecode(policy).Statement[0].Condition == {
      StringEquals = {
        "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
        "token.actions.githubusercontent.com:sub" = "repo:${var.github_repo}:environment:${name}-${var.environment}"
      }
    }])
    error_message = "Only the corresponding GitHub environment and AWS audience are allowed."
  }
}
