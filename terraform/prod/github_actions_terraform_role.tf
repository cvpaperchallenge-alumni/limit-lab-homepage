resource "aws_iam_role" "terraform_actions" {
  name = "terraform-deploy-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Federated = aws_iam_openid_connect_provider.github_actions.arn }
        Action    = "sts:AssumeRoleWithWebIdentity"
        Condition = {
          StringEquals = {
            "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
            "token.actions.githubusercontent.com:sub" = "repo:${var.github_repo}:environment:terraform-prod"
          }
        }
      }
    ]
  })
}

data "aws_caller_identity" "current" {}

resource "aws_iam_role_policy" "terraform_actions" {
  name = "maintain-limitlab-website"
  role = aws_iam_role.terraform_actions.name
  policy = templatefile("${path.module}/../terraform_permissions.tftpl", {
    account       = data.aws_caller_identity.current.account_id
    environment   = "prod"
    hosted_zone   = data.aws_route53_zone.host_domain.zone_id
    origins       = { site = local.bucket_name, cdn = local.cdn_bucket_name }
    distributions = [module.s3_cloudfront, module.cdn_s3_cloudfront]
  })
}

output "terraform_deploy_role_arn" {
  description = "ARN of the IAM role assumed by GitHub Actions for Terraform deployment."
  value       = aws_iam_role.terraform_actions.arn
}
