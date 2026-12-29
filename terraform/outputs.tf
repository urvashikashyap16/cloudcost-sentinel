output "orphan_volume_id" {
  value = aws_ebs_volume.orphan.id
}

output "unused_eip_allocation_id" {
  value = aws_eip.unused.allocation_id
}

output "scanner_user" {
  value = aws_iam_user.scanner.name
}
