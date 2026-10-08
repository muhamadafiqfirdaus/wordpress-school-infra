output "distribution_domain_name" {
  description = "CloudFront domain name; point the school's DNS record at this"
  value       = aws_cloudfront_distribution.this.domain_name
}

output "distribution_id" {
  description = "CloudFront distribution ID"
  value       = aws_cloudfront_distribution.this.id
}