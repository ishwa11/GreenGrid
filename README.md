# GreenGrid Energy – Solar Farm Operations Portal

Cloud infrastructure and reliability engineering mini-capstone.

## Cloud
Amazon Web Services (AWS) – Asia Pacific (Mumbai), `ap-south-1`

## Infrastructure
Terraform-managed VPC, public subnet, internet gateway, security group, Ubuntu 22.04 EC2 instance and versioned encrypted S3 artifact bucket.

The instance uses SSH key authentication, with port 22 restricted to the administrator's public IPv4 CIDR. It has no attached IAM role and does not use SSM. Terraform provisioning still requires AWS credentials from the AWS CLI, environment, or an approved profile.

## Configuration
Ansible, Docker and Flask.

## Application
Run the app and tests locally from the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
pytest
python -m app.main
```

The dashboard listens on port 8000. `GET /health`, `GET /version` and
`GET /api/facilities` provide health, release version and synthetic facility
data. Set `APP_VERSION` to label a release. Set `SIMULATE_FAILURE=true` to
return HTTP 503 responses for a controlled outage demonstration.

Build and run the container with `docker build -t greengrid-portal:1.0.0 .`
and `docker run --rm -p 80:8000 -e APP_VERSION=1.0.0 greengrid-portal:1.0.0`.

## Deploy with Ansible
Run these commands from the repository root on the SSH control host. The
inventory uses the `ubuntu` account and the private key generated for EC2.

```bash
ansible-galaxy collection install -r ansible/requirements.yml
ansible-playbook -i ansible/inventory.ini ansible/site.yml \
	-e "ansible_host=$(terraform -chdir=terraform output -raw vm_public_ip)"
```

The deployment checks `/health` after starting the container. For an approved
incident exercise, run `ansible/incident-failure.yml`; recover by rerunning
`ansible/site.yml`, which restores healthy mode.

## GitHub Actions
`.github/workflows/portal.yml` runs the application tests and builds the Docker
image for pushes and pull requests. It also checks `/health` every five minutes
and supports a manual check from the Actions tab. In the GitHub repository,
open **Settings > Secrets and variables > Actions > Variables**, select **New
repository variable**, and set the name to `PORTAL_HEALTH_URL`. Set its value
to `http://<EC2-public-IP>/health`; retrieve the IP from the repository root
with `terraform -chdir=terraform output -raw vm_public_ip`.

The scheduled monitor runs from GitHub-hosted infrastructure and needs no AWS
instance role or SSM. A failed run is visible in Actions; configure GitHub
notifications for failed workflow runs to receive email alerts. Update the
variable if the instance is replaced and its public IP changes.

## CI/CD
GitHub Actions tests the app and builds a versioned Docker image on pushes and
pull requests. Ansible performs the AWS deployment; CI does not deploy it.

## Observability
GitHub Actions checks public health every five minutes. Flask request/error
logs include request IDs. Prometheus/Grafana dashboards and external alert
notifications are not configured yet.

See [the FinOps analysis](documentation/finops-analysis.md) for the deployed
resource inventory, cost model, optimization recommendations, and approved
cleanup procedure.

See [the backup and recovery procedure](documentation/backup-recovery.md) for
the versioned S3 source backup and restore drill.

## Incident Management
Controlled failure, monitoring, RCA, recovery and validation.
See [the operational runbook](documentation/operational-runbook.md) for
deployment, triage, recovery, SLI/SLO, and rollback procedures.

## Environment
Development – Individual project.

See [the project status report](documentation/project-status-report.md) for
verified results, evidence, and remaining capstone requirements.

