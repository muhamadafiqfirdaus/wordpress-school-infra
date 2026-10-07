output "endpoint" {
  description = "Hostname WordPress will use to connect to the database"
  value       = aws_db_instance.this.address
}

output "db_name" {
  description = "Name of the WordPress database"
  value       = aws_db_instance.this.db_name
}

output "secret_arn" {
  description = "ARN of the secret storing the database credentials"
  value       = aws_db_instance.this.master_user_secret[0].secret_arn
}