locals {
  name_prefix = "${var.project_name}-${var.environment}"

  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}

module "network" {
  source = "./modules/network"

  name_prefix = local.name_prefix
  vpc_cidr    = var.vpc_cidr
}


module "security" {
  source = "./modules/security"

  name_prefix = local.name_prefix
  vpc_id      = module.network.vpc_id
}

module "database" {
  source = "./modules/database"

  name_prefix   = local.name_prefix
  db_subnet_ids = module.network.db_subnet_ids
  db_sg_id      = module.security.db_sg_id


}


module "iam" {
  source = "./modules/iam"

  name_prefix   = local.name_prefix
  db_secret_arn = module.database.secret_arn
}