
variable "aws_region" {
  description = "AWS deployment region."
  type        = string
  default     = "us-east-2"
}

variable "project_name" {
  description = "Project identifier."
  type        = string
  default     = "workflow-saas"
}

variable "instance_type" {
  description = "EC2 instance type for the demo environment."
  type        = string
  # 4 GB de RAM y elegible en el Free Plan.
  default = "c7i-flex.large"
}

variable "root_volume_size" {
  description = "Encrypted root EBS volume size in GiB."
  type        = number
  default     = 30
}

variable "allowed_cidr" {
  description = "Public CIDR allowed to access HTTP and HTTPS. Use 0.0.0.0/0 for a public demo."
  type        = string
  default     = "0.0.0.0/0"
}

variable "environment" {
  description = "Deployment environment."
  type        = string
  default     = "demo"
}
