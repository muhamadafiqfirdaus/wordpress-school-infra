output "certificate_arn" {
  description = "ARN of the ACM certificate"
  value       = aws_acm_certificate.this.arn
}

output "validation_records" {
  description = "DNS records to create at the domain's DNS provider to validate the certificate"
  value       = aws_acm_certificate.this.domain_validation_options
}

