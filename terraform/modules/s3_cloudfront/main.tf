terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "5.82.2"
    }
  }

  required_version = "= 1.10.3"
}

resource "aws_s3_bucket" "cloudfront_origin" {
  bucket        = var.bucket_name
  force_destroy = false

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_s3_bucket_public_access_block" "cloudfront_origin" {
  bucket                  = aws_s3_bucket.cloudfront_origin.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_cors_configuration" "cloudfront_origin" {
  bucket = aws_s3_bucket.cloudfront_origin.id

  cors_rule {
    allowed_headers = ["*"]
    allowed_methods = ["GET", "HEAD"]
    allowed_origins = ["*"]
    expose_headers  = ["ETag"]
    max_age_seconds = 3000
  }
}

resource "aws_cloudfront_origin_access_control" "cloudfront_origin" {
  name                              = var.origin_access_control_name
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_s3_bucket_policy" "cloudfront_origin" {
  bucket     = aws_s3_bucket.cloudfront_origin.id
  depends_on = [aws_s3_bucket_public_access_block.cloudfront_origin]
  policy = templatefile("${path.module}/bucket_policy.json.tpl", {
    bucket_name    = aws_s3_bucket.cloudfront_origin.id
    cloudfront_arn = aws_cloudfront_distribution.s3_distribution.arn
  })
}

resource "aws_cloudfront_function" "directory_index" {
  count   = var.serve_directory_indexes ? 1 : 0
  name    = "${var.bucket_name}-index"
  runtime = "cloudfront-js-2.0"
  comment = "Serve Next.js directory indexes on the website"
  publish = true
  code    = file("${path.module}/directory-index.js")
}

resource "aws_cloudfront_distribution" "s3_distribution" {

  enabled             = "true"
  http_version        = "http2"
  is_ipv6_enabled     = "true"
  price_class         = "PriceClass_All"
  retain_on_delete    = "false"
  default_root_object = "index.html"

  aliases = var.own_domain_names.aliases != null ? var.own_domain_names.aliases : []
  origin {
    domain_name              = aws_s3_bucket.cloudfront_origin.bucket_regional_domain_name
    origin_id                = aws_s3_bucket.cloudfront_origin.id
    origin_access_control_id = aws_cloudfront_origin_access_control.cloudfront_origin.id
    connection_attempts      = "3"
    connection_timeout       = "10"
  }

  viewer_certificate {
    # If custom domain name is not specified, use the default certificate.
    cloudfront_default_certificate = var.own_domain_names.acm_certificate_arn == null ? true : false

    # If custom domain name is specified, use the ACM certificate.
    acm_certificate_arn = var.own_domain_names.acm_certificate_arn == null ? null : var.own_domain_names.acm_certificate_arn

    ssl_support_method       = "sni-only"
    minimum_protocol_version = var.own_domain_names.acm_certificate_arn == null ? "TLSv1" : "TLSv1.2_2021"
  }

  default_cache_behavior {
    response_headers_policy_id = aws_cloudfront_response_headers_policy.security.id
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    compress                   = "true"
    default_ttl                = "60"
    max_ttl                    = "60"
    min_ttl                    = "60"
    smooth_streaming           = "false"
    target_origin_id           = aws_s3_bucket.cloudfront_origin.id
    viewer_protocol_policy     = "redirect-to-https"

    dynamic "function_association" {
      for_each = aws_cloudfront_function.directory_index
      content {
        event_type   = "viewer-request"
        function_arn = function_association.value.arn
      }
    }

    forwarded_values {
      query_string = false

      cookies {
        forward = "none"
      }
    }
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }
}
