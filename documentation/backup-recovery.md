# Portal Backup and Recovery Procedure

## What is backed up

The backup script archives the Flask app, Dockerfile, runtime requirements, and Ansible deployment role/playbooks. It writes the archive to the Terraform-managed S3 artifact bucket, which has public access blocked, server-side encryption enabled, and versioning enabled. Terraform state, tfvars, SSH keys, and AWS credentials are excluded.

The backup includes the current Git commit in `manifest.txt`. Keep the output S3 URI and SHA-256 checksum with the evidence for the exercise. Backups and old S3 object versions incur storage charges; retain only approved recovery points.

## Create a backup

Run from the repository root with valid AWS credentials and the `aws-dev` Terraform workspace selected:

```bash
set -euo pipefail
terraform -chdir=terraform workspace select aws-dev
bash scripts/backup_portal.sh
```

The script prints an S3 URI and archive checksum. Record both. A successful S3 upload is not a restore test.

## Restore and verify

First create a backup and copy the exact S3 URI printed by `backup_portal.sh`.
Do not type the example placeholder `s3://BUCKET/KEY` literally. Restore extracts
to a new `/tmp` directory by default and never overwrites the working tree. Use
fail-fast shell mode so a failed restore cannot be hidden by a later health check.

```bash
set -euo pipefail
RESTORE_DIR=$(bash scripts/restore_portal.sh 's3://<actual-bucket>/<actual-key>')
IP=$(terraform -chdir=terraform output -raw vm_public_ip)
ansible-playbook -i ansible/inventory.ini ansible/site.yml \
  -e "ansible_host=$IP" \
  -e "portal_source_dir=$RESTORE_DIR" \
  -e "portal_version=restore-$(date -u +%Y%m%dT%H%M%SZ)"
curl --fail --show-error "http://$IP/health"
```

Capture the Ansible output, S3 object version/metadata, and final HTTP 200 response as recovery evidence. The restore builds an image from the recovered source on the EC2 host; it does not restore Terraform state or an EC2 disk snapshot.

## Preconditions and limitations

- Log in using the approved AWS profile and verify `aws sts get-caller-identity` before transferring artifacts. Do not put temporary credentials in scripts or files.
- The operator needs permission to read/write the artifact bucket and run the Ansible deployment over SSH.
- Obtain peer/trainer approval before a recovery deployment that changes the live portal.
- The bucket has versioning but no lifecycle expiration policy. Review retention and storage costs before adding one.
- This procedure backs up application/deployment files only. Terraform state remains local and is not a disaster-recovery backup.