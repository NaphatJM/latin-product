# Implementation plan

This plan defines future work. Start implementation only after authorization and the approvals relevant to the task. See [TASKS.md](plans/TASKS.md) for execution details and [TEST-PLAN.md](plans/TEST-PLAN.md) for verification.

| Milestone | Dependency and sequence | Exit evidence |
| --- | --- | --- |
| M1 Feasibility | TASK-01 and TASK-02 can proceed independently. TASK-03 defines demo access and policy. | Representative fixtures, proposed geometry contract, hardware/provider evidence and browser budget. |
| M2 Manual planner | TASK-04 provides projects, manual room creation and uploads. TASK-11 seeds the product catalog. TASK-07 connects editing and saves. | Create and reopen rectangle and L-shaped designs, place real products and preserve dimensions. |
| M3 Photo reconstruction | TASK-05 and TASK-06 connect the authorized worker to projects and the editor. Can run in parallel with catalog and sharing work once contracts exist. | Demo photo produces an empty shell. Failure recovery, quotas and publication are exercised. |
| M4 Templates, sharing and checkout | TASK-12 provides templates, image/link sharing and copy. TASK-13 connects the multi-shop cart and checkout simulation. | Guest sees a shared design and seller sources. Signed-in user copies the design and gets one demo confirmation. |
| M5 Demo acceptance | TASK-09 verifies the end-to-end paths. TASK-10 applies to the selected demo deployment. | Demo evidence covers manual and photo starts, editing, sharing, privacy and simulated purchase. |

## Infrastructure, data and interfaces

Confirm OQ-005 topology before deployment. Set up the private database, broker, storage and a separate GPU worker in approved environments. Apply reviewed additive migrations and check production deployment settings. Validate network egress and secret injection. Build the API in domain order, publish OpenAPI after contract tests, and verify browser/worker conformance against a shared scene fixture. Exercise reconnection, data restoration and backing out a release before access to a hosted demo.

## Definition of done

- Deliverables are mapped to approved requirement IDs and acceptance criteria.
- Backend checks and affected unit, integration, API, end-to-end and security cases pass in representative environments.
- A working scene remains available during failed retries and stale saves. A shared image, linked product list, independent copy and one simulated checkout confirmation are verified.
- Logs and metrics cover recovery, usage and performance without exposing private data.
- Demo-blocking decisions have owners and approval records. Measured acceptance evidence, operating procedures and updated documentation are available from the repository.
