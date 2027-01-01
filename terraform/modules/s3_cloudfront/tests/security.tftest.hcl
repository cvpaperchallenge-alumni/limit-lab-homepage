mock_provider "aws" {}

variables {
  bucket_name                = "example-origin"
  origin_access_control_name = "example-control"
  own_domain_names = {
    acm_certificate_arn = "arn:aws:acm:us-east-1:123456789012:certificate/00000000-0000-0000-0000-000000000000"
    aliases             = ["example.org"]
  }
}

run "protect_distribution_and_origin" {
  command = plan

  assert {
    condition = (
      aws_cloudfront_distribution.s3_distribution.viewer_certificate[0].minimum_protocol_version == "TLSv1.2_2021" &&
      aws_cloudfront_distribution.s3_distribution.default_cache_behavior[0].viewer_protocol_policy == "redirect-to-https"
    )
    error_message = "独自ドメインでは HTTPS に転送し、TLS 1.2 以上を使用してください。"
  }

  assert {
    condition     = !aws_s3_bucket.cloudfront_origin.force_destroy
    error_message = "ファイルが残っているバケットを強制削除しないでください。"
  }

  assert {
    condition = anytrue([
      for statement in jsondecode(templatefile("bucket_policy.json.tpl", {
        bucket_name = var.bucket_name, cloudfront_arn = "arn:aws:cloudfront::123456789012:distribution/EXAMPLE"
      })).Statement :
      try(
        statement.Effect == "Deny" && statement.Principal == "*" &&
        statement.Action == "s3:*" && statement.Condition.Bool["aws:SecureTransport"] == "false" &&
        statement.Condition.Bool["aws:PrincipalIsAWSService"] == "false" &&
        contains(statement.Resource, "arn:aws:s3:::example-origin") &&
        contains(statement.Resource, "arn:aws:s3:::example-origin/*"),
        false
      )
    ])
    error_message = "バケットとファイルの両方で HTTP を拒否してください。"
  }

  assert {
    condition = anytrue([
      for statement in jsondecode(templatefile("bucket_policy.json.tpl", {
        bucket_name = var.bucket_name, cloudfront_arn = "arn:aws:cloudfront::123456789012:distribution/EXAMPLE"
      })).Statement :
      try(
        statement.Effect == "Allow" && statement.Principal.Service == "cloudfront.amazonaws.com" &&
        statement.Action == "s3:GetObject" &&
        statement.Condition.StringEquals["AWS:SourceArn"] == "arn:aws:cloudfront::123456789012:distribution/EXAMPLE",
        false
      )
    ])
    error_message = "指定した CloudFront からの読み取りを維持してください。"
  }
}

run "check_storage_and_headers" {
  command = plan

  assert {
    condition = (
      aws_s3_bucket_public_access_block.cloudfront_origin.block_public_acls &&
      aws_s3_bucket_public_access_block.cloudfront_origin.ignore_public_acls &&
      aws_s3_bucket_public_access_block.cloudfront_origin.block_public_policy &&
      aws_s3_bucket_public_access_block.cloudfront_origin.restrict_public_buckets
    )
    error_message = "バケットの公開防止をすべて有効にしてください。"
  }

  assert {
    condition = (
      aws_cloudfront_response_headers_policy.security.security_headers_config[0].strict_transport_security[0].access_control_max_age_sec >= 31536000 &&
      aws_cloudfront_response_headers_policy.security.security_headers_config[0].content_type_options[0].override &&
      aws_cloudfront_response_headers_policy.security.security_headers_config[0].referrer_policy[0].referrer_policy == "strict-origin-when-cross-origin" &&
      alltrue([for directive in ["frame-ancestors 'none'", "base-uri 'self'"] :
        strcontains(aws_cloudfront_response_headers_policy.security.security_headers_config[0].content_security_policy[0].content_security_policy, directive)
      ]) &&
      anytrue([for item in aws_cloudfront_response_headers_policy.security.custom_headers_config[0].items :
        item.header == "Permissions-Policy" && strcontains(item.value, "microphone=()")
      ])
    )
    error_message = "通信、読み込み、ブラウザの機能を制限するヘッダーを確認してください。"
  }
}

run "allow_public_document_embedding" {
  command = plan
  variables {
    allow_embedding = true
  }

  assert {
    condition     = !strcontains(aws_cloudfront_response_headers_policy.security.security_headers_config[0].content_security_policy[0].content_security_policy, "frame-ancestors")
    error_message = "CDN の資料は外部サイトに埋め込める設定にしてください。"
  }
}

run "website_directory_indexes" {
  command = plan
  variables {
    serve_directory_indexes = true
  }
  assert {
    condition = (
      length(aws_cloudfront_function.directory_index) == 1 &&
      aws_cloudfront_function.directory_index[0].publish &&
      one(aws_cloudfront_distribution.s3_distribution.default_cache_behavior[0].function_association).event_type == "viewer-request"
    )
    error_message = "サイトでは配信前にページのパスを変換してください。"
  }
}

run "cdn_paths_are_unchanged" {
  command = plan
  assert {
    condition = (
      length(aws_cloudfront_function.directory_index) == 0 &&
      length(aws_cloudfront_distribution.s3_distribution.default_cache_behavior[0].function_association) == 0
    )
    error_message = "資料用 CDN のパスは変更しないでください。"
  }
}
