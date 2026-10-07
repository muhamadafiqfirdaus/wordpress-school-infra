output "instance_profile_name" {

  description = "Name of the instance profile for the WordPress EC2 instances"
  value       = aws_iam_instance_profile.app.name

}

