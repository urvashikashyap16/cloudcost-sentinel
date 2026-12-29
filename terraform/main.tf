# Lab setup: creates a few small "wasted" resources so you can watch the
# scanner find them, plus a read-only IAM user for scheduled scans.
#
#   terraform init
#   terraform apply      # creates the demo resources
#   python -m sentinel.cli --region us-east-1
#   terraform destroy    # ALWAYS run this afterwards so you are not billed
#
# Cost while it runs: about $0.01 per hour. Destroy it the same day.

terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project = "cloudcost-sentinel-lab"
    }
  }
}

data "aws_availability_zones" "available" {
  state = "available"
}

# An EBS volume that is never attached to anything (wasted storage)
resource "aws_ebs_volume" "orphan" {
  availability_zone = data.aws_availability_zones.available.names[0]
  size              = var.orphan_volume_gb
  type              = "gp3"
  tags = {
    Name = "sentinel-lab-orphan-volume"
  }
}

# A snapshot of that volume (old snapshots are another common waste)
resource "aws_ebs_snapshot" "orphan" {
  volume_id = aws_ebs_volume.orphan.id
  tags = {
    Name = "sentinel-lab-snapshot"
  }
}

# An Elastic IP that is not attached to any instance (billed hourly)
resource "aws_eip" "unused" {
  domain = "vpc"
  tags = {
    Name = "sentinel-lab-unused-eip"
  }
}

# A volume tagged keep=true: the scanner must skip this one
resource "aws_ebs_volume" "protected" {
  availability_zone = data.aws_availability_zones.available.names[0]
  size              = 1
  type              = "gp3"
  tags = {
    Name = "sentinel-lab-protected"
    keep = "true"
  }
}
