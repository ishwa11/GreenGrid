# GreenGrid FinOps Analysis

## Scope and estimate basis

- AWS account: training account; region: `ap-south-1` (Mumbai).
- Estimate window: 730 hours per month, assuming continuous operation.
- Pricing date: 2026-12-23. Use the AWS Pricing Calculator and the account's current rate/credits before presenting a final total. The figures below are estimates, not observed billing.
- Billing data and measured utilization were not available during this review.

## Resource inventory and cost model

| Resource | Deployed configuration | Monthly quantity assumption | Cost entry |
|---|---|---:|---:|
| EC2 compute | 1 Ubuntu `t3.micro`, On-Demand, `ap-south-1` | 730 instance-hours | Enter current Linux On-Demand rate in the AWS Pricing Calculator; cost = hourly rate x 730. |
| Root EBS volume | 12 GB encrypted `gp2`; delete-on-termination enabled | 12 GB-month while the instance exists | Enter current `gp2` rate for `ap-south-1`; cost = per-GB-month rate x 12. The volume continues to incur storage cost while the instance is stopped. |
| Public IPv4 | One auto-assigned public address while instance is running | 730 address-hours | At the published $0.005/address-hour rate, approximately **$3.65/month** before credits or account-specific adjustments. Recheck the current rate. |
| S3 artifact bucket | One private, versioned bucket with SSE-S3 | Actual current and noncurrent object GB-months and requests | Unknown until object sizes and versions are measured. Use the S3 Standard `ap-south-1` rate and request charges in the calculator. |
| VPC networking | One VPC, subnet, internet gateway, route table/association, and security group; no NAT Gateway | One month | These control-plane resources have no hourly resource charge. Internet data transfer may be billed separately. No NAT Gateway avoids its hourly and per-GB charges. |
| EC2 key pair | One public key registered with EC2 | One key pair | No recurring EC2 charge. Keep the private key only on the administrator's machine. |
| GitHub Actions | Test/build on pushes and pull requests; scheduled health probe every five minutes | Varies with run duration and GitHub plan | Outside AWS billing. Check the repository's Actions usage and plan allowance. |

Compute, disk, and S3 are intentionally left as calculator entries rather than guessed rates. Record the calculator estimate and assumptions here before final presentation:

| Estimate component | Monthly USD |
|---|---:|
| EC2 compute | Pending calculator quote |
| EBS root volume | Pending calculator quote |
| Public IPv4 (730 hours at $0.005/hour) | $3.65 |
| S3 storage and requests | Pending usage measurement and calculator quote |
| Data transfer | Pending usage estimate |
| **Estimated total** | **Incomplete until pending entries are priced** |

## Utilization and recommendations

- EC2 utilization was not measured in this review. Collect CPU and network utilization before considering a size change; obtain human approval before resizing or deletion.
- The deployed T3 instance uses unlimited CPU credits. Review CPU credit balance and surplus-credit charges in account metrics/billing. Consider standard credit mode only after reviewing performance impact and obtaining approval.
- Stop the instance when it is not needed to reduce compute charges. A stop releases its auto-assigned public IPv4, so its address and `PORTAL_HEALTH_URL` may change after restart. The EBS root volume remains billable while stopped.
- Keep the S3 bucket private and encrypted. Versioning preserves old object versions, which also consume storage. Measure both current and noncurrent versions and apply a lifecycle policy only after retention requirements are agreed.
- The single-instance design has no NAT Gateway, load balancer, or multi-AZ duplication. It is a low-complexity training design, not a high-availability production design.
- The GitHub availability job runs every five minutes. Review Actions usage if run-minute allowances or cost become a concern.

## Human-approved cleanup procedure

1. Confirm the training exercise is complete and record required screenshots, logs, incident reports, and recovery artifacts outside the resources being deleted.
2. Confirm any required S3 artifacts are downloaded and restorable. Do not assume bucket versioning alone is a tested backup.
3. Select the AWS Terraform workspace and verify account and region:

   ```bash
   cd ~/GreenGrid
   terraform -chdir=terraform workspace select aws-dev
   aws sts get-caller-identity
   terraform -chdir=terraform output aws_region
   ```

4. Review the proposed deletion and obtain trainer/owner approval before proceeding:

   ```bash
   terraform -chdir=terraform plan -destroy
   ```

5. Only after approval, destroy from the same `aws-dev` workspace and confirm Terraform reports completion:

   ```bash
   terraform -chdir=terraform destroy
   ```

6. Verify the EC2 instance, EBS volume, public IPv4, VPC resources, key pair, and S3 bucket are absent. If S3 has versioned objects, follow the approved retention and version cleanup procedure; `force_destroy` is disabled intentionally.

Never destroy the Azure historical state or use the `default` Terraform workspace for AWS cleanup. Do not resize or delete resources without human approval.