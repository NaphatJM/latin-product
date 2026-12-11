# Implementation plan

This plan defines future work. Start implementation only after authorization and the approvals relevant to the task. See [TASKS.md](plans/TASKS.md) for execution details and [TEST-PLAN.md](plans/TEST-PLAN.md) for verification.

| Milestone | Dependency and sequence | Exit evidence |
| --- | --- | --- |
| M1 Feasibility | TASK-01 and TASK-02 can proceed independently. TASK-03 defines pilot identity and policy. | Authorized representative fixtures, hardware/provider evidence, shared editable manifest and browser budget. |
| M2 Web foundation | TASK-04 establishes database/storage/API for projects and verified images. TASK-05 adds durable job status. | Private resources, validated input and restart-safe job control. |
| M3 Reconstruction | TASK-06 connects worker stages, egress checks and scene publication to M1/M2. | Target pipeline passes acceptance. Failure recovery, quotas and publication tested. |
| M4 Editor and export | TASK-07 adds browser controls and save/reopen. TASK-08 packages a pinned revision. | Real or representative authorized scene completes upload-to-export path. |
| M5 Release readiness | TASK-09 verifies end-to-end contracts. TASK-10 exercises deployment, rollback and restore. | Operator signs off on access, privacy, licensing, budgets, monitoring and recovery. |

## Infrastructure, data and interfaces

Confirm OQ-005 topology before deployment. Set up the private database, broker, storage and separate GPU/CPU workers in approved environments. Apply reviewed additive migrations and check production deployment settings. Validate network egress and secret injection. Build the API in domain order, publish OpenAPI after contract tests, and verify browser/worker conformance against a shared scene fixture. Exercise reconnection, data restoration and backing out a release before pilot access.

## Definition of done

- Deliverables are mapped to approved requirement IDs and acceptance criteria.
- Backend checks and affected unit, integration, API, end-to-end and security cases pass in representative environments.
- A working scene remains available during failed retries and stale saves. Export compatibility is verified in the approved viewer.
- Logs and metrics cover recovery, usage and performance without exposing private data.
- Release-blocking decisions have owners and approval records. Measured acceptance evidence, operating procedures and updated documentation are available from the repository.
