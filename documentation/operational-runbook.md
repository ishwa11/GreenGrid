# GreenGrid Operational Runbook

## Service

- Service: GreenGrid Solar Operations Portal
- Region: AWS `ap-south-1`
- Compute: one Ubuntu EC2 instance, configured over SSH with Ansible
- Container: `greengrid-portal`, HTTP port 80 to container port 8000
- Health endpoint: `http://<EC2-public-IP>/health`
- Synthetic application version: `1.0.0`

The public IP is dynamic. From the repository root, obtain the current value with:

```bash
terraform -chdir=terraform output -raw vm_public_ip
```

## Deploy and verify

Run from the repository root on the SSH control host. The AWS instance must be reachable over SSH and port 80.

```bash
IP=$(terraform -chdir=terraform output -raw vm_public_ip)
ansible-playbook -i ansible/inventory.ini ansible/site.yml \
  -e "ansible_host=$IP"
curl --fail --show-error "http://$IP/health"
```

Expected health response: HTTP 200 with `status` set to `healthy`. The deployment playbook fails if this check does not pass.

## Triage

1. Check `http://<EC2-public-IP>/health` and record the response status and `X-Request-ID`.
2. Check the GitHub Actions availability workflow and record its run URL and result.
3. Collect application logs; correlate entries by request ID:

   ```bash
   ssh -i ~/.ssh/greengrid-aws ubuntu@"$IP" \
     'sudo docker logs --since 15m --tail 200 greengrid-portal'
   ```

4. Check Docker service and container state over SSH:

   ```bash
   ssh -i ~/.ssh/greengrid-aws ubuntu@"$IP" \
     'sudo systemctl status docker --no-pager; sudo docker ps -a'
   ```

Do not include credentials, private keys, or Terraform state in incident evidence.

## Controlled incident and recovery

Run only with peer or trainer approval because this deliberately makes the portal unavailable:

```bash
ansible-playbook -i ansible/inventory.ini ansible/incident-failure.yml \
  -e "ansible_host=$IP"
```

Expected result: Ansible observes HTTP 503, prints its request ID, and reports no failed hosts. Capture the playbook output, external health response, and container logs.

Recover by restoring normal configuration:

```bash
ansible-playbook -i ansible/inventory.ini ansible/site.yml \
  -e "ansible_host=$IP"
curl --fail --show-error "http://$IP/health"
```

Record the detection, approval, remediation, and verified recovery timestamps in the incident record. The verified exercise is documented in [INC-001](INC-001-incident-report.md).

## SLI, SLO, and error budget

- SLI: successful external `/health` probes divided by all scheduled probes in a rolling 30-day window. HTTP 200 with `status=healthy` is successful; non-200 responses, invalid response bodies, and connection failures are unsuccessful.
- Proposed SLO: at least 99% successful probes over 30 days.
- Error budget: 1% of the window, equal to 7 hours 12 minutes of equivalent downtime in a 30-day month (about 86 five-minute probe intervals).
- Current measurement status: the GitHub Actions workflow performs a five-minute scheduled probe, but no durable time-series or monthly SLI calculation is configured. The SLO is a target, not a measured result.

The workflow is visible in GitHub Actions. Email or other notification delivery depends on repository/user notification settings and must be verified separately.

## Rollback and limitations

The current deployment builds the container on the EC2 host from the checked-out source. To roll back, identify a known-good Git commit, check out that revision on the control host, rerun the normal Ansible deployment, verify `/health`, then return to the working branch. Record the selected commit and approval in the change/incident record.

This is not an immutable-artifact rollback: no image registry or automatic release promotion is configured. The S3 bucket is encrypted and versioned, but application artifacts have not yet been uploaded or restored from it. The EC2 public IPv4 address can change after stop/start or replacement. The single-instance design has no high availability or automated failover.