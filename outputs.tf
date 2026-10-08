output "cloudfront_domain_name" {
  description = "Cloudfront domain name; create a DNS record pointing the school at this"
  value       = module.cdn.distribution_domain_name
}

output "cloudfront_distribution_id" {
  description = "Cloudfront distribution ID"
  value       = module.cdn.distribution_id
}

output "alb_dns_name" {
  description = "DNS name of the application load balancer"
  value       = module.alb.alb_dns_name
}

output "vpc_id" {
  description = "VPC ID"
  value       = module.network.vpc_id
}

output "asg_name" {
  description = "Auto Scaling Group name"
  value       = module.compute.asg_name

}

output "db_endpoint" {
  description = "RDS database endpoint"
  value       = module.database.endpoint
}

output "db_secret_arn" {
  description = "RDS database secret ARN"
  value       = module.database.secret_arn
}

output "acm_validation_records_alb" {
  description = "ACM validation records for the ALB certificate"
  value       = module.acm_alb.validation_records
}

output "acm_validation_records_cloudfront" {
  description = "ACM validation records for the CloudFront certificate"
  value       = module.acm_cloudfront.validation_records
}

