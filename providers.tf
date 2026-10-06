provider "aws" {
  region = var.aws_region

  default_tags {
    tags = local.common_tags
  }
}

#CloudFront only accepts ACM cerftificates in the us-east-1 region, so we need to create a separate provider for that region
provider "aws" {
  alias  = "us_east_1"
  region = "us-east-1"

  default_tags {
    tags = local.common_tags
  }
}