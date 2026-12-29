variable "region" {
  description = "AWS region for the lab resources"
  type        = string
  default     = "us-east-1"
}

variable "orphan_volume_gb" {
  description = "Size of the unattached demo volume"
  type        = number
  default     = 1
}
