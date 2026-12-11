# TASK-04 remaining work: decisions for review

Status: technical direction approved with conditions by the owner on 2026-12-12. This does not close TASK-02 or TASK-04. Existing owner-approved upload limits and retention periods remain in force; no public release or provider access is implied. Web Lead review and fixture conformance, including manual, photo and template compatibility, remain required.

## Manual rooms and browser contract

Propose retaining the current manual manifest fields and footprint order for rectangle and L-shape. Identify a wall by the zero-based index of its starting footprint vertex; it runs to the next vertex, wrapping at the end. Distances are metres along that directed edge. Represent an opening as `{ "wall": 0, "type": "door", "offset": 1.0, "width": 0.9, "height": 2.1, "sill": 0.0 }`. Types are `door` and `window`; `offset` is the distance to the opening's left edge when traversing the directed wall, and `sill` is the distance above the floor. Require finite values, nonnegative offset and sill, positive width and height, and bounds within the wall and room height. Doors have zero sill. Reject openings whose interiors overlap on the same wall. Preserve openings in the manifest and reload them unchanged.

The browser would use the same versioned manifest and provide accessible inputs for the two approved shapes and their openings, submit them through the owner-scoped API and render the resulting room. Web Lead review must confirm winding, wall identity, rendering and shared Scene v1 conformance, including photo and template compatibility; this proposal alone is not that review.

## Private uploads and cleanup

Propose private S3-compatible development storage with separate staging and verified keys, time-limited operation-scoped URLs and access checked against the active project owner. Before verification, freeze the exact uploaded object by version or a conditional copy to a fresh private key; validate the frozen bytes and bind the verified asset to their SHA-256. Never serve a staging object as verified. On failures, leave recoverable staged data for reconciliation. Finalization uses database locking and idempotent replay; an immutable verified key and checksum reconcile interrupted writes.

Apply the approved 24-hour staging/intermediate and seven-day post-job raw-photo schedule. Recheck current references and concurrent activity before deletion; retain assets needed by saved scenes and other protected derived dependencies. Source and intermediate references alone do not extend their retention. Defer post-job cleanup until the job lifecycle exists, without inventing a termination time. A cleanup process must safely retry storage failures and never assume an object was deleted merely because its database record changed.

The exact signed URL expiry, storage provider capabilities, browser origin and deployment topology require configuration and review before deployment. Decoder and S3 client dependencies require license, runtime boundary and lockfile records under repository rules. Verify owner isolation, malformed media, expiry, concurrent completion and cleanup with PostgreSQL and actual private object storage in addition to controlled doubles.

## Required approvals and remaining evidence

The Product Owner must approve opening semantics and any unresolved scene and storage boundary decisions. The Web Lead must record shared Scene v1 and fixture conformance under TASK-02. Approval of this proposal alone cannot establish the required integration test evidence or close those gates. Record outcomes in the relevant requirements, API, database, business rules, security, task and test documents as implementation is accepted.
