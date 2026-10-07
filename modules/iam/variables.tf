variable "name_prefix" {
  description = "Prefix for naming resources"
  type        = string
}

variable "db_secret_arn" {
  description = "ARN of the secret storing the database credentials"
  type        = string

}