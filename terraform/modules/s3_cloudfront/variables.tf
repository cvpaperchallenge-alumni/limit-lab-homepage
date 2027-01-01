variable "bucket_name" {
  type        = string
  description = "The name of the S3 bucket."
}

variable "origin_access_control_name" {
  type        = string
  description = "The name of the CloudFront origin access control."
}

variable "own_domain_names" {
  type = object({
    acm_certificate_arn = optional(string)
    aliases             = optional(list(string))
  })
  description = "The own domain names."
  default = {
    acm_certificate_arn = null
    aliases             = null
  }
}

variable "allow_embedding" {
  type        = bool
  description = "Allow public CDN documents to be displayed in frames."
  default     = false
}

variable "serve_directory_indexes" {
  type        = bool
  description = "Map website page paths to their exported HTML files."
  default     = false
}
