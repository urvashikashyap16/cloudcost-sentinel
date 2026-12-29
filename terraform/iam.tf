# Read-only identity for the weekly GitHub Actions scan.
# Least privilege: it can describe resources but cannot change or delete anything.

resource "aws_iam_user" "scanner" {
  name = "cloudcost-sentinel-scanner"
}

data "aws_iam_policy_document" "scanner_read_only" {
  statement {
    sid = "DescribeOnly"
    actions = [
      "ec2:DescribeVolumes",
      "ec2:DescribeAddresses",
      "ec2:DescribeSnapshots",
      "ec2:DescribeInstances",
      "s3:ListAllMyBuckets",
      "s3:GetLifecycleConfiguration",
    ]
    resources = ["*"]
  }
}

resource "aws_iam_user_policy" "scanner" {
  name   = "cloudcost-sentinel-read-only"
  user   = aws_iam_user.scanner.name
  policy = data.aws_iam_policy_document.scanner_read_only.json
}
