# TASK-05 durable jobs and Mock Photo

Status is proposed. This document starts the backend design for FR-003, FR-004 and NFR-003. It uses the locally verified TASK-04 project and upload APIs. TASK-04 remains subject to the shared Scene v1 review under TASK-02.

See the [Room Studio integration analysis](ROOM-STUDIO-INTEGRATION.md) for the frontend boundary, persistence model and evidence from the AI team's demo.

## Decisions and dependencies

| Decision | Evidence needed |
| --- | --- |
| Scene v1 and fixture | Web Lead records conformance for manual, photo and template scenes under TASK-02. Product Owner or delegate approves the photo fixture and prepared empty-shell output. Record photo and shell digests and the fixture and profile versions. |
| Fixture submission | The proposed Jobs API accepts a verified project asset ID, while public Mock Photo requires an approved fixture selection. Confirm how the selection acquires a project-scoped source reference before fixing the wire payload. A successful TASK-04 upload proves media validation, and fixture authorization requires its own check. |
| OQ-004 | Approve the job deadline, lease and heartbeat intervals, recovery attempts and backoff, polling cadence, submission rate and concurrency limits, and operator controls before enabling Mock Photo. Verify the values against queue delay and worker recovery in the demo environment. |

For owner review, keep `source_asset_id` as the request field and require an exact match between the verified asset digest and a server-maintained approved fixture entry. That entry pins the shell digest and fixture version. This would reuse the upload API and preserve project ownership. Approval requires the actual photo and shell and a Scene v1 conformance record.

Proposed local demo settings for OQ-004 are a 5-minute job deadline from submission, a 60-second lease renewed every 15 seconds, reconciliation every 10 seconds, two automatic recovery attempts with 5- and 15-second backoff, and status polling every 2 seconds while active. Limit new submissions and user retries together to 6 per account per minute, with one active job per project, two per account and four across the demo. An operator can pause new submissions and inspect or reconcile outstanding work. Verify these limits in the Compose environment before adopting them.

The internal submission service checks the verified upload association and delegates fixture authorization and version resolution to the caller-supplied policy. Tests supply controlled policies. The API and worker still need the approved policy and limits before exposing the Mock flow.

## Backend sequence

1. In a database transaction, resolve the active owner and project and validate a same-project verified source and the approved fixture association. Lock the project while checking the project-scoped idempotency key and creating the job and first outbox record. Hash the canonical operation, target and request so replays return the original job and conflicting reuse returns 409. Capture the effective profile on first submission. Active owners read status and list jobs through the project boundary.
2. Persist the claimable state before handing the outbox message to Celery so an early delivery can claim the job. Send only the job ID and record successful dispatch after broker acknowledgement. Periodic reconciliation retries unsent entries and recovers queued jobs whose dispatch did not lead to a claim, within the approved limits. A crash between send and bookkeeping can produce duplicate deliveries. PostgreSQL decides whether a delivery can claim work.
3. Claim under a row lock and increment the fence. Check the current fence, lease expiry and expected state before renewing the lease or recording any worker result. Recover expired running work through bounded retry. Recover expired validation with a new fence and the compatible staged result, or fail when recovery is exhausted. Compatibility checks cover the source digest, fixture and profile versions, and output schema. An active owner can retry a failed job by creating a linked job after rechecking source availability and fixture eligibility.
4. The Mock worker loads the approved prepared candidate from private storage. Validate the shell and its metadata against Scene v1, including the empty object list, Mock provenance and uncalibrated scale. Stage immutable artifacts before publication. In one database transaction lock the project before the job, recheck authorization, the lease, the fence and the validating state, then create the scene and its first revision, update the project pointer and mark the job successful. Return the scene ID after commit.
5. Cancellation before claim transitions directly to cancelled. Claimed work enters cancelling and reaches cancelled at a safe boundary or through expired-lease reconciliation. Cancellation and publication serialize on the job row. A cancellation winner prevents publication. A publication winner causes cancellation to return a conflict. Failed and cancelled jobs preserve the previous project scene.
6. Record the actual terminal timestamp for the approved post-job raw-photo policy. Reconcile staged artifacts and check references and concurrent activity before cleanup. Keep logs to identifiers, transitions, timing and sanitized error codes. The Mock worker operates on approved local fixture artifacts without inference calls.

## Verification

Run the backend cases on the main Compose PostgreSQL, Redis and MinIO stack with controlled fixtures. Record the build, fixture version and case outcomes.

| Case | Backend evidence |
| --- | --- |
| T-03 | Fetch durable status in a fresh authenticated session. Verify successful atomic publication and reject an incomplete shell while preserving the previous scene. |
| T-04 | Use independent PostgreSQL transactions for concurrent submissions and cancel versus publish. Exercise duplicate dispatch, broker-send replay, worker loss during running and validation, expired cancellation, and a stale fence. Check compatible and changed checkpoint metadata, bounded recovery and terminal-state immutability. |
| T-01 and Mock T-05 | Exercise ownership, inactive accounts and CSRF through the job endpoints. Reject unapproved fixtures and verify zero outbound inference calls. |

Browser reload, labels and opening the published result in the editor remain part of full product acceptance.

See [reconstruction jobs](../specs/reconstruction-jobs.md), [API](../docs/API.md#jobs), [database](../docs/DATABASE.md), [business rules](../docs/BUSINESS-LOGIC.md#job-states), [security](../docs/SECURITY.md), [implementation plan](../IMPLEMENTATION_PLAN.md) and [test plan](TEST-PLAN.md).
