# GreenGrid – Phase 1 Infrastructure Planning

## Project
Solar Farm Operations and Reliability Portal.

## Cloud provider and region
Amazon Web Services (AWS) – Asia Pacific (Mumbai), `ap-south-1`.

## Architecture
- VPC: 10.20.0.0/16
- Public workload subnet: 10.20.1.0/24 in a standard Availability Zone (Local Zones excluded), with an internet gateway and default route
- Security group: SSH restricted to the administrator CIDR; HTTP and HTTPS public
- Ubuntu 22.04 LTS EC2 instance: configurable instance type, default `t3.micro`
- EC2 key pair imported from the administrator's SSH public key
- Versioned, encrypted S3 bucket for deployment and recovery artifacts
- Terraform-managed infrastructure

## Application and operations

The Ubuntu 22.04 EC2 instance hosts the Dockerized Flask
Solar Farm Operations Portal.

Ansible installs Docker, builds the application image,
deploys the container and verifies application health.

GitHub Actions runs automated application tests and builds
a Docker image.

A separate GitHub Actions workflow monitors the public
/health endpoint every five minutes.

Application deployment is performed using Ansible over SSH.

Prometheus and Grafana are not currently deployed.
## Security
SSH key authentication is used; the matching private key stays with the administrator.
The security group restricts SSH to the administrator's public IPv4 CIDR.
Only HTTP and HTTPS are otherwise exposed publicly.
The EC2 instance has no attached IAM role and does not use SSM.
The S3 bucket blocks public access and enables versioning and server-side encryption.
The EC2 root volume is encrypted and IMDSv2 is required.

## Network design
The workload subnet is public: its route table sends internet-bound traffic
through an internet gateway, and the EC2 instance receives a public IP.
No NAT Gateway or load balancer is planned. SSH ingress must use the
administrator's current public IPv4 CIDR, normally a `/32`.

## Cost and limitations
A single small EC2 instance, gp2 root volume and S3 storage are selected to
limit cost. Actual charges depend on region, instance runtime, disk and
storage; confirm estimates with the AWS Pricing Calculator. Stop or terminate
the instance when it is not required, after preserving needed evidence.
High availability and production disaster recovery are outside this
development environment's initial scope.

## Azure service equivalents
| AWS service | Azure equivalent |
|---|---|
| VPC | Virtual Network |
| Subnet and route table | Subnet and route table |
| Security Group | Network Security Group |
| EC2 | Azure Virtual Machine |
| S3 | Azure Blob Storage |
| IAM instance role (not used) | Managed Identity (not used) |
| CloudWatch | Azure Monitor |

## Terraform state transition
The existing local Terraform state belongs to the earlier Azure deployment.
Do not use that state to plan or apply this AWS configuration. Preserve it as
Azure evidence and initialize AWS in a separate Terraform workspace or a
separate state backend before provisioning.

## Implementation status
AWS architecture and Terraform configuration prepared.
Deployment is pending AWS sandbox permission, key-pair input and quota validation.
