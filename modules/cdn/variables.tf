variable "name_prefix" {
  description = "Prefix for naming resources"
  type        = string
}

variable "domain_name" {
  description = "Domain name of the school website"
  type        = string
}

variable "alb_dns_name" {
  description = "DNS name of the Application Load Balancer used as the origin"
  type        = string
}

variable "certificate_arn" {
  description = "ARN of the ACM certificate for the CloudFront distribution"
  type        = string
}