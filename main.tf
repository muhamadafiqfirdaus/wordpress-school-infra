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

module "acm_alb" {
  source = "./modules/acm"

  domain_name = var.domain_name

}

module "acm_cloudfront" {
  source = "./modules/acm"

  providers = {
    aws = aws.us_east_1
  }

  domain_name = var.domain_name
}

module "alb" {
  source = "./modules/alb"

  name_prefix       = local.name_prefix
  vpc_id            = module.network.vpc_id
  public_subnet_ids = module.network.public_subnet_ids
  alb_sg_id         = module.security.alb_sg_id
  certificate_arn   = module.acm_alb.certificate_arn
}

module "compute" {
  source = "./modules/compute"

  name_prefix           = local.name_prefix
  aws_region            = var.aws_region
  app_sg_id             = module.security.app_sg_id
  instance_profile_name = module.iam.instance_profile_name
  db_endpoint           = module.database.endpoint
  db_name               = module.database.db_name
  db_secret_arn         = module.database.secret_arn
  app_subnet_ids        = module.network.app_subnet_ids
  target_group_arn      = module.alb.target_group_arn

}

module "cdn" {
  source = "./modules/cdn"

  name_prefix     = local.name_prefix
  domain_name     = var.domain_name
  certificate_arn = module.acm_cloudfront.certificate_arn
  alb_dns_name    = module.alb.alb_dns_name
}