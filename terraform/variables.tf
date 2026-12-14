variable "aws_region" {
  description = "AWS region to deploy the SRE Practice Lab"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Resource name prefix"
  type        = string
  default     = "edupulse-sre-lab"
}

variable "instance_type" {
  description = "EC2 instance type (t3.small or t3.medium recommended for full monitoring stack)"
  type        = string
  default     = "t3.small"
}

variable "ssh_cidr" {
  description = "Your public IP CIDR allowed for SSH access (e.g., 203.0.113.10/32)"
  type        = string
  default     = "0.0.0.0/0"
}

variable "key_pair_name" {
  description = "Optional existing AWS EC2 Key Pair name for SSH access"
  type        = string
  default     = ""
}
