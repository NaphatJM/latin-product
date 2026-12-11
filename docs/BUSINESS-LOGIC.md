# Business rules

| Rule | Invariant | Requirement |
| --- | --- | --- |
| BR-001 | An active account is required for product operations. Project ownership applies transitively to uploads, jobs, scenes, assets and exports. Approved catalog assets are available to active pilot users. | NFR-001 |
| BR-002 | One verified image per job. A required-object set is fixed by the validated job configuration and detection stage before object generation begins. Failures MUST NOT silently remove an item from that set. | FR-002, FR-004 |
| BR-003 | Only a complete, validated result can publish a scene. Insert the first revision, update the project pointer and mark job success atomically. A failed or cancelled later job leaves the previously published scene available. | FR-004 |
| BR-004 | Terminal job states are immutable. User retry creates a linked job with the original inputs and configuration, rechecking access, consent and provider policy. A changed configuration creates a fresh submission. | FR-003, NFR-003 |
| BR-005 | An object keeps its stable ID across revisions. Mesh references are immutable. A save adds one revision only when the expected base matches. | FR-005, FR-006 |
| BR-006 | Export resolves assets and transforms from its pinned revision. Failures affect export status only. | FR-007 |
| BR-007 | Authorize every outbound provider call by stage, data, consent and budget. Paid inference is disabled. A provider failure can use only an approved, eligible fallback. | NFR-002, NFR-004 |
| BR-008 | Protect media still referenced by retained jobs, revisions or exports. Cleanup eligibility requires a reference check and the approved retention policy. | NFR-007 |

## Job states

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> QUEUED
    QUEUED --> RUNNING
    RUNNING --> WAITING_PROVIDER
    WAITING_PROVIDER --> QUEUED
    RUNNING --> RETRYING
    RETRYING --> QUEUED
    RUNNING --> VALIDATING
    VALIDATING --> SUCCEEDED
    RUNNING --> FAILED
    VALIDATING --> FAILED
    WAITING_PROVIDER --> FAILED
    RETRYING --> FAILED
    PENDING --> CANCELLED
    QUEUED --> CANCELLED
    WAITING_PROVIDER --> CANCELLED
    RETRYING --> CANCELLED
    RUNNING --> CANCELLING
    VALIDATING --> CANCELLING
    CANCELLING --> CANCELLED
```

- `PENDING` awaits dispatch and `QUEUED` awaits a claim. A recoverable lost lease from `RUNNING` uses `RETRYING`. A lost lease during `VALIDATING` resumes validation from the same compatible staged result under a new fenced lease or fails when its recovery budget expires.
- `WAITING_PROVIDER` means the eligible provider is temporarily unavailable or quota is exhausted. `RETRYING` applies bounded backoff to recoverable errors. A wait or retry can fail when its deadline or attempt budget expires.
- Cancellation is cooperative. For a claimed job, finalize at a safe boundary. Publication and cancellation compete on the same authoritative state transition. When cancellation wins, publication is rejected. When publication wins, the cancel request returns a conflict. Expired cancelling jobs can be finalized by reconciliation.
- Progress is a stage label and an optional estimate. When known, compute it from validated completed stage weights and current stage progress using weights approved during PoC. Reserve 100% for successful publication. A resumed job derives progress from compatible checkpoints.
- The scene declares Y-up, nominal metres and uncalibrated scale. Use finite vectors, radians with XYZ Euler order, and strictly positive scale values. Room shell and furniture remain separate nodes.

See [database](DATABASE.md) and [test plan](../plans/TEST-PLAN.md).
