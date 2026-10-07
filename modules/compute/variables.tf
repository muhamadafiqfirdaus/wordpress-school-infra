variable "name_prefix" {
  description = "Prefix for naming resources"
  type        = string
}

variable "aws_region" {
  description = "AWS region, used by the startup script to reach Secrets Manager"
  type        = string
}

variable "instance_type" {
  description = "EC2 instance type for the WordPress server"
  type        = string
  default     = "t3.micro"
}

variable "app_sg_id" {
  description = "ID of the security group to use for the EC2 instance"
  type        = string
}

variable "instance_profile_name" {
  description = "Name of the IAM instance profile to attach to the EC2 instance"
  type        = string
}

variable "db_endpoint" {
  description = "Endpoint of the RDS database"
  type        = string
}

variable "db_name" {
  description = "Name for the RDS database"
  type        = string
}

variable "db_secret_arn" {
  description = "ARN of the secret in AWS Secrets Manager"
  type        = string
}