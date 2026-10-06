output "vpc_id" {
  description = "The ID of the VPC"
  value       = aws_vpc.this.id
}

output "public_subnet_ids" {
  description = "List of IDs for the public subnets"
  value       = aws_subnet.public[*].id
}

output "app_subnet_ids" {
  description = "List of IDs for the application subnets"
  value       = aws_subnet.app[*].id
}

output "db_subnet_ids" {
  description = "List of IDs for the database subnets"
  value       = aws_subnet.db[*].id
}