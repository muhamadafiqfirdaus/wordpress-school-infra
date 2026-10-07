variable "name_prefix" {
  description = "Prefix for naming resources"
  type        = string
}

variable "db_subnet_ids" {
  description = "IDs of the private database subnets"
  type        = list(string)
}

variable "db_sg_id" {
  description = "ID of the security group attached to the database"
  type        = string
}

variable "db_name" {
  description = "Name of the WordPress database"
  type        = string
  default     = "wordpress"
}

variable "db_username" {
  description = "Master username for the database"
  type        = string
  default     = "wpadmin"
}

variable "instance_class" {
  description = "The instance type of the RDS instance"
  type        = string
  default     = "db.t3.micro"
}

variable "multi_az" {
  description = "Keep a standby copy in a second Availability Zone"
  type        = bool
  default     = true
}

