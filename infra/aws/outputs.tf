
output "instance_id" {
  description = "EC2 instance identifier."
  value       = aws_instance.application.id
}

output "public_ip" {
  description = "Public IP assigned to the instance."
  value       = aws_instance.application.public_ip
}

output "region" {
  description = "AWS deployment region."
  value       = var.aws_region
}

output "application_security_group" {
  description = "Application security group."
  value       = aws_security_group.application.id
}
