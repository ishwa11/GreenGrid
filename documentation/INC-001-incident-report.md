# INC-001 - Solar Operations Portal Unavailable

## Incident record

| Field | Value |
|---|---|
| Status | Resolved |
| Priority | High (training exercise) |
| Service | GreenGrid Solar Operations Portal |
| Environment | AWS training environment, `ap-south-1` |
| Impact | Portal health endpoint and dashboard returned HTTP 503 during the controlled exercise. |
| Data impact | None; facility data is synthetic and in memory. |

## Timeline (UTC)

| Time | Event | Evidence |
|---|---|---|
| 19:47:33 | Failure-mode container started and Gunicorn became available. | `incident-container-logs.txt` |
| 19:47:34 | Ansible health probe received HTTP 503, request ID `5347fdf614024a519ef217f26b238024`. | `incident-failure-playbook.txt`, `incident-container-logs.txt` |
| 19:47:34 | External health check received HTTP 503, request ID `dfcee49ced384e3d9725be196eaa5b5b`. | `incident-health-503.txt`, `incident-container-logs.txt` |
| 19:47:56 | Normal Ansible deployment completed; health returned HTTP 200, version `1.0.0`. | `incident-recovery-playbook.txt`, `incident-health-recovered.txt` |

The confirmed interval between the first captured 503 and the recovered 200 was 22 seconds. The exact start of user-visible impact was not independently measured.

## Root cause and resolution

The incident playbook deliberately set `SIMULATE_FAILURE=true` on the portal container. The Flask request handler then returned HTTP 503 for requests and logged each error with a request ID. This was a controlled application-configuration failure, not an EC2, network, or release failure.

The operator reran the standard Ansible deployment, which restored `SIMULATE_FAILURE=false`. The playbook verified HTTP 200 before completing. No infrastructure changes were required.

## Detection and evidence

The failure was detected by the Ansible HTTP health probe and confirmed by an external `curl` check. The response IDs are correlated with application logs in `incident-container-logs.txt`. Both playbooks completed with zero failed or unreachable hosts.

An external monitoring alert or notification was not configured or captured for this exercise. The health-check and log evidence demonstrate detection, but do not demonstrate automated alert delivery.

## Approval and communication

This was an operator-initiated training simulation. A separate peer/trainer approval record was not captured; attach it if required by the exercise assessor.

Stakeholder update: “The GreenGrid portal was intentionally placed into an unavailable state for a controlled reliability exercise. The health check returned HTTP 503, and the service was restored and verified healthy at 19:47:56 UTC. No facility data was lost.”

## Follow-up actions

- Configure an external availability probe and an alert/notification path; capture alert evidence during a future approved exercise.
- Proposed availability SLI: successful HTTP 200 health probes divided by all valid health probes over the measurement window.
- Proposed training SLO: at least 99% successful probes over 30 days. The measurement and alert are not yet implemented, so this is a target, not a measured result.
- For a future incident, record peer/trainer approval and the exact impact start time in the ticket before remediation.

## Evidence files

- `evidence/incident-failure-playbook.txt`
- `evidence/incident-health-503.txt`
- `evidence/incident-container-logs.txt`
- `evidence/incident-recovery-playbook.txt`
- `evidence/incident-health-recovered.txt`