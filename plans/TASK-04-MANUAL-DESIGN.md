# TASK-04 manual room and upload design proposal

Status: the owner approved the manual geometry and upload limits on 2026-12-12 and the remaining direction subject to conditions in [TASK-04 remaining proposal](TASK-04-REMAINING-PROPOSAL.md). TASK-02 and shared Scene v1 conformance remain outstanding. No public release is implied by this document.

## Manual room extension point

Keep the project and scene services independent of individual room shapes. A `ManualRoomBuilder` interface accepts a validated shape payload and returns a normalized floor footprint, height and openings. A registry selects a builder by an explicit shape identifier. Rectangle and L-shape builders implement the same interface; an additional builder can be registered without modifying project creation or revision persistence. Reject unknown identifiers. Builders are application code, not dynamically loaded user input.

The API serializer validates the outer request and delegates shape-specific validation to the selected builder. The builder has no database, request, storage or provider dependencies. A domain service calls it, then atomically creates the scene and initial immutable revision and updates the project pointer. It checks active owner access and refuses to replace an existing scene implicitly. Persist the normalized, versioned manifest, not a Python class name or builder-specific internal state. Scene reads use the stored manifest rather than rerunning the builder, so adding a new builder cannot silently alter existing rooms.

Approved initial manual inputs, pending shared Scene v1 conformance:

```json
{"shape":"rectangle","width":4.0,"length":5.0,"height":2.8}
```

```json
{"shape":"l_shape","width":6.0,"length":5.0,"height":2.8,"cutout_width":2.0,"cutout_length":2.0}
```

Dimensions are finite positive numbers in metres. The cutout must be strictly smaller than the outer rectangle on both axes. The rectangle occupies `(0,0)` through `(width,length)` on the X/Z plane; the L-shape removes the corner adjacent to `(width,length)`. Each builder returns the resulting simple footprint and height. Output uses Y-up, manual source and measured scale, revision 1 and no furniture. Opening semantics are in the approved [remaining proposal](TASK-04-REMAINING-PROPOSAL.md); shared Scene v1 conformance still requires Web Lead review.

The current backend uses numerical safety bounds of 0.000001–10,000 metres for input dimensions and at most 10,000 metres in absolute footprint coordinates, with 3–256 vertices and edges at least 0.000001 metres long. It rejects duplicate vertices, self-intersections and degenerate area after normalization, including output from newly registered builders. Footprints use positive signed area in X/Z coordinates. A wall index is the index of its starting vertex and remains stable for the stored footprint; no renumbering is performed on reload. Opening bounds and overlap comparisons allow a tolerance of 1e-9 metres; inputs are retained without rounding. These technical safeguards do not set a final room-size or browser-performance policy.

The persistence service and serializer must not assume there are only two registered shapes. A new shape supplies its own validation and normalization and must satisfy the shared footprint invariants. Version any incompatible manifest change and preserve historical readers. Photo reconstruction and templates use separate source adapters that ultimately produce the same approved scene contract; they do not need to inherit from a manual room builder.

## Upload limits for review

Owner-approved initial configurable PoC limits: JPEG, PNG or WebP; 10 MiB per file; at most 20 megapixels and at most 8,192 pixels on either side; exactly one image per reconstruction request. Allow at most 10 unexpired pending upload sessions per account and 20 new sessions per account per hour. A project may retain multiple verified assets subject to the existing lifecycle; no project-wide lifetime count is proposed. These values still need fixture compatibility and public-release verification.

Enforce the declared size when creating a scoped upload and enforce actual object size and decoded dimensions on finalization. Inspect actual format, reject a mismatch with the declared type, invalid, truncated or animated images, decompression bombs and metadata inconsistent with decoded content. Calculate SHA-256 over the exact bytes frozen as the verified asset. Bound the read and decoder resources, and fail closed on storage or validation errors. The staging object must not be mutable after verification: use a storage version or conditional copy to a new immutable verified key, and bind verification to those exact bytes. Concurrent finalization must return the same asset or safely retry, and expired or unauthorized sessions must not issue access.

Use private storage and short-lived scoped URLs. Staging cleanup follows the 24-hour schedule in the implementation plan and must recheck references and concurrent activity. The existing seven-day raw-photo rule applies after job termination. Future pilot imagery and external processing remain gated by the existing consent and provider decisions.

## Verification and dependencies

The Django runtime adds Boto3 (Apache-2.0) for scoped S3 operations and Pillow (MIT-CMU) for bounded image validation. `product_backend/uv.lock` pins these and the S3 client dependencies Botocore and S3Transfer (Apache-2.0) and JMESPath (MIT). The upload service does not invoke the AI runtime.

- T-11: validate both footprints and dimensions; reject nonfinite, nonpositive, degenerate and unsupported input; create no scene on failure; verify owner isolation, atomic creation and reload without a job or upload. Exercise a third test builder to demonstrate the extension boundary.
- T-01: verify unauthenticated, inactive and cross-account project and scene access and CSRF on writes.
- T-02: verify matching and forged formats, corruption, byte and pixel limits, expiration, immutable verified identity, concurrent completion and reference-safe cleanup, including storage failures.
- Reconcile the implemented manual payload with the shared Scene v1, API, database and browser contracts. Configure private storage and its URL, concurrency and cleanup semantics before enabling uploads. PostgreSQL and object-storage integration checks remain necessary for acceptance.
