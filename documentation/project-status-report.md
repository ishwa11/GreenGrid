# GreenGrid Solar Operations Portal - Project Status Report

**Report date:** 2026-12-23  
**Implementation baseline reviewed:** `6075b00` (`Add S3 portal backup and recovery`)  
**Repository state:** `main` is pushed to `origin/main`; this report and the README correction are local changes awaiting commit.

## Executive summary

The AWS training deployment is operational. Terraform provisions the network, EC2 host, security controls, and private S3 artifact bucket. Ansible deploys the Flask portal in Docker over SSH. The GitHub Actions test/build workflow and external health check have both passed. A controlled HTTP 503 incident was detected and recovered, and an S3 source backup was restored and redeployed successfully.

This is a single-instance training environment, not a production-ready or highly available service. Cost totals, monitoring metrics/notifications, architecture diagram, screenshots, pull-request evidence, and several security/recovery controls remain incomplete.

## Delivered implementation

### AWS infrastructure

- Region: `ap-south-1` (Mumbai); Terraform AWS workspace: `aws-dev`.
- VPC CIDR `10.20.0.0/16`, workload subnet `10.20.1.0/24`, internet gateway, route table, and public route.
- The subnet selects a standard Availability Zone, excluding Local Zones. This was changed after the first selection, `ap-south-1-del-1a`, did not support the EC2 launch configuration.
- One Ubuntu 22.04 `t3.micro` EC2 instance in `ap-south-1a`, with a 12 GB encrypted `gp2` root volume and IMDSv2 required.
- SSH key-pair authentication; port 22 is restricted to the configured administrator CIDR. No EC2 IAM role or SSM is used.
- Security group permits public HTTP/HTTPS. The app is served over HTTP; TLS termination is not configured.
- Private S3 artifact bucket with public access blocked, SSE-S3 encryption, and versioning enabled. No NAT Gateway or load balancer is provisioned.
- Terraform state is local and ignored by Git. It is not remote or backed up by the app backup procedure.

### Application and container

- Flask dashboard displays Coimbatore (480 kW, Operational), Madurai (210 kW, Warning), and Tirunelveli (0 kW, Offline).
- Summary calculation is 3 facilities, 690 kW generation, and 1 facility offline.
- Endpoints: `/health`, `/version`, and `/api/facilities`.
- `APP_VERSION` labels the release. `SIMULATE_FAILURE=true` deliberately returns HTTP 503.
- Request IDs are returned in `X-Request-ID` and included in request/error logs.
- Docker image uses Gunicorn and a non-root runtime user; container health check calls `/health`.

### Configuration and delivery

- Ansible installs Docker, copies source, builds a version-tagged image on EC2, runs the container on port 80, and verifies health.
- The incident playbook enables the controlled outage and asserts HTTP 503. The normal playbook restores healthy mode and asserts HTTP 200.
- Ansible can deploy from a recovered source directory using `portal_source_dir`.
- GitHub Actions runs tests and builds a Docker image on push/pull request. A separate manual/scheduled job checks the public `/health` endpoint every five minutes using repository variable `PORTAL_HEALTH_URL`.
- Releases are deployed with Ansible; CI does not publish an image to a registry or automatically deploy to AWS.

## Verified results and evidence

| Check | Result |
|---|---|
| Terraform formatting and validation | Passed after correcting the EC2 volume/AZ configuration and repairing an invalid resource label. |
| Application tests | 4 passed: health/version, facility data/summary, dashboard metadata, and controlled failure. |
| Docker build and local health smoke test | Passed; `/health` returned HTTP 200. |
| Ansible syntax checks | Both normal and incident playbooks passed. |
| Initial deployment and public health check | Successful; health returned HTTP 200, version `1.0.0`. |
| GitHub Actions push run | Passed test/build job. |
| GitHub Actions manual availability run | Passed after correcting the repository variable name to `PORTAL_HEALTH_URL`. |
| Incident simulation | HTTP 503 at 19:47:34 UTC; request ID `dfcee49ced384e3d9725be196eaa5b5b`. Application log contains the matching ID and the Ansible probe ID. |
| Incident recovery | HTTP 200 at 19:47:56 UTC; 22 seconds between first captured 503 and recovered 200. Exact user-impact start was not measured. |
| S3 source backup | 7,017-byte archive; upload completed. Version ID: `95E6RjrQfd3ylejgMdmD29Ja3m88OZ5Z`. |
| Restore drill | Restore extraction, Ansible deployment from the restored source, and final fail-fast health check exited successfully. The restore HTTP response was not separately saved as evidence. |

The incident evidence is under `documentation/evidence/`. The incident analysis is in [INC-001](INC-001-incident-report.md). The backup/restore procedure is in [backup-recovery.md](backup-recovery.md).

Backup object: `s3://greengrid-dev-artifacts-r83ay4j2/backups/ba9572e/20261223T203708Z/portal.tar.gz`  
SHA-256: `82a7ced083cb46404bd2f9fd0b456f1a75fc8ec77d9145dd012dcd79637114b4`

## Cost and reliability position

- The resource inventory and cleanup procedure are in [finops-analysis.md](finops-analysis.md).
- At 730 running hours, the public IPv4 estimate is about $3.65/month at $0.005/address-hour, before credits/adjustments. EC2, EBS, S3, and data-transfer calculator entries are still pending; there is no final monthly total or observed billing analysis.
- EC2 CPU/network utilization has not been reviewed. The T3 instance is in unlimited CPU-credit mode; check surplus-credit charges before deciding whether standard mode is appropriate.
- Proposed availability SLI: successful healthy HTTP probes divided by all scheduled probes. Proposed SLO: 99% over 30 days, with a 7h12m equivalent monthly error budget. The probe runs every five minutes, but no durable time series or monthly SLI calculation is configured.
- GitHub Actions exposes failed monitor runs. Email/notification delivery depends on GitHub user/repository settings and has not been verified.
- The 99% SLO and cost estimates are targets/estimates, not measured operational results.

## Remaining capstone work

1. Generate and commit the AWS architecture diagram and capture browser/console screenshots. `documentation/screenshots/` was empty at report time.
2. Complete the AWS Pricing Calculator estimate for `t3.micro`, 12 GB `gp2`, S3 current/noncurrent versions, requests, and outbound data; record assumptions and the total in the FinOps report.
3. Configure and demonstrate an alert/notification path; add CPU, request/error, and response-time metrics or clearly document the training-scope limitation. Prometheus/Grafana are not deployed.
4. Demonstrate feature-branch and pull-request review; current work was pushed directly to `main`.
5. Record peer/trainer approval for the incident exercise and any recovery/deletion action. The existing incident report notes that a separate approval record was not captured.
6. Test a second Ansible run and record idempotency results. The deployment rebuilds the image on the host; immutable image publishing and automated release rollback are not implemented.
7. Review production security: enable HTTPS/TLS before real use, verify the SSH CIDR remains current, and document state backup/remote locking. No Terraform remote backend or EC2 snapshot recovery is configured.
8. Keep the live instance until required evidence is collected. Run Terraform destroy only after trainer/owner approval, verified artifact recovery, and review of the destroy plan.