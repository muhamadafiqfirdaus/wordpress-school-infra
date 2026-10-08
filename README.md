# WordPress School Website on AWS

Terraform code that builds the AWS infrastructure for a school website running on WordPress.

```
Visitors -> CloudFront -> Application Load Balancer -> EC2 (Auto Scaling, 1 to 4) -> RDS MySQL
```

- HTTPS on CloudFront and on the load balancer
- WordPress servers in an Auto Scaling group: add one when CPU is above 80% for 30 minutes, remove one when below 40% for 30 minutes
- RDS MySQL, Multi-AZ, encrypted, no public address
- Security groups and network ACLs on every tier
- Least-privilege IAM role for the servers, no SSH

The code is split into eight modules and creates 54 resources.

## Status

Not deployed. The code was verified with `terraform validate` and `terraform plan` only, to avoid cost. The saved plan is in `plan-output.txt`.

## Layout

| Path | Content |
|---|---|
| `main.tf`, `variables.tf`, `outputs.tf`, `providers.tf`, `versions.tf` | Root module |
| `terraform.tfvars` | Input values. `domain_name` is a placeholder |
| `modules/` | `network`, `security`, `database`, `iam`, `acm`, `alb`, `compute`, `cdn` |
| `plan-output.txt` | Output of `terraform plan` |
| `docs/` | Documentation (PDF) and `check_plan.py` |

## Review without deploying

Needs Terraform 1.9.0 or newer and AWS credentials with read-only access. Nothing is created.

```
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan
```

Expected: `Plan: 54 to add, 0 to change, 0 to destroy.`

Optional, to compare the plan with the requirements:

```
terraform plan -out=school.tfplan
terraform show -json school.tfplan > plan.json
python docs/check_plan.py plan.json
```

Expected: `57 of 57 checks passed`

## Documentation

`docs/WordPress-School-Website-on-AWS.pdf` covers the system diagram, the module structure, every module's inputs and outputs, the security and scaling design, the test plan and results, known limitations, and how to deploy.
