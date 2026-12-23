output "aws_region" {
  value = var.aws_region
}

output "vm_public_ip" {
  value = aws_instance.main.public_ip
}

output "vm_name" {
  value = aws_instance.main.tags["Name"]
}

output "artifact_bucket" {
  value = aws_s3_bucket.artifacts.bucket
}

output "ssh_command" {
  value = "ssh -i <private-key-path> ubuntu@${aws_instance.main.public_ip}"
}
