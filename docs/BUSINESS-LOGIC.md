# Business rules

| Rule | Invariant | Requirement |
| --- | --- | --- |
| BR-001 | An active account is required to edit or copy a design and use the cart or checkout. Ownership applies to private resources. Guests may read published designs and associated product details through a share link. | NFR-001 |
| BR-002 | One verified image per job. Validate the complete empty shell before publishing. Existing movable furniture is excluded from the photo-derived scene. | FR-002, FR-004 |
| BR-003 | Only a complete, validated result can publish a reconstructed scene. Insert its first revision, update the project pointer and mark job success atomically. A failed or cancelled later job leaves the previously published scene available. | FR-004 |
| BR-004 | Terminal job states are immutable. User retry creates a linked job with the original inputs and configuration, rechecking access, consent and provider policy. A changed configuration creates a fresh submission. | FR-003, NFR-003 |
| BR-005 | An object keeps its stable ID across revisions. Mesh references are immutable. A save adds one revision only when the expected base matches. | FR-005, FR-006 |
| BR-006 | If FR-007 is approved, export resolves assets and transforms from its pinned revision. Failures affect export status only. | FR-007 (deferred) |
| BR-007 | Authorize every outbound provider call by stage, data, consent and budget. Paid inference is disabled. A provider failure can use only an approved, eligible fallback. | NFR-002, NFR-004 |
| BR-008 | Protect media used by active work and retained derived revisions or exports. Terminal job lineage retains source identity and checksum. Raw bytes expire under the approved schedule after the last associated job terminates. | NFR-007 |
| BR-009 | Manual creation stores a valid dimensioned shell with an initial revision without a photo or a job. | FR-008 |
| BR-010 | A placed product retains the catalog variant’s dimensions and identity. Only approved assets and sources appear in the planner. The product list aggregates instances by variant. | FR-005, FR-009 |
| BR-011 | Starting from a template or copying a shared design creates an independent private project. Copy only the published layout and eligible assets. | FR-010, FR-011 |
| BR-012 | A share link reveals a pinned, revocable projection of a saved revision and its product list. Source media, private metadata and private file URLs remain owner-scoped. | FR-011, NFR-001, NFR-007 |
| BR-013 | A single simulated checkout uses server-side fixture prices and produces one confirmation per attempt. It never charges or sends a supplier order. Direct seller purchases have no platform tracking record. | FR-012 |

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
- Scenes are Y-up and use metres. Manual geometry uses entered dimensions. Photo-derived geometry is nominal and marked uncalibrated unless calibration has been approved and applied. Use finite vectors, radians with XYZ Euler order, and strictly positive scale values. Room shell and furniture remain separate nodes.

See [database](DATABASE.md) and [test plan](../plans/TEST-PLAN.md).
