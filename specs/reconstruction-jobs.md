# Reconstruction Jobs

## Overview and business objective

The public PoC uses an approved photo fixture and returns a prepared rectangular empty shell labeled Mock, with approximate scale. TASK-05 exercises the real queue and worker. TASK-06 integrates Real AI separately after AI team evidence and approval. Reconstruct room geometry and exclude existing movable furniture from the published scene. The requirements are FR-003, FR-004, NFR-002, NFR-003, NFR-004, NFR-005. See [SPEC.md](../SPEC.md).

## Actors, permissions and preconditions

For the local Mock Photo flow, the approved synthetic reference is selected by its verified SHA-256 and resolves to the pinned empty-shell GLB. The fixture and polling contract are in the [backend handoff](../docs/BACKEND-HANDOFF.md).

Owner can submit, poll, cancel and retry. A service worker may claim and process assigned jobs. Only authorized operators approve routes. Mock Photo requires an approved fixture and configured execution limits. Real AI additionally requires verified source scope and an approved pipeline profile. External calls require authorized PoC data or an approved pilot provider and recorded consent.

## Main workflow

Persist job and outbox. The Mock worker loads the prepared scene candidate. The Real AI worker estimates room structure, suppress movable furniture as needed, then build and normalize the shell. Validate its geometry and publish the shell and empty object list atomically. Exact methods and provider choices remain subject to TASK-01.

## Alternative workflows

Recover supported transient failures within budget. Wait for a provider when policy allows, or fail at the deadline. Cancellation stops at a safe boundary. User retry creates a linked job and uses compatible validated checkpoints.

## Inputs, outputs and validation

Input is verified source asset and effective profile, plus consent when needed. Output is job status and scene ID only after publication. Store Job, JobStage, DispatchOutbox, ConsentRecord and Asset data. Worker normalizes the immutable shell GLB and validates it against the scene contract. Mark photo-derived scale uncalibrated unless an approved calibration path has been applied.

## Business logic, errors and edge cases

An incomplete or invalid room shell means failure after authorized recovery is exhausted. A failed new job preserves the prior scene. Duplicate messages, expired leases and cancel/publication races must respect fenced state. Denied consent, unavailable provider or exhausted free quota cannot trigger unauthorized calls. Apply the relevant invariants in [BUSINESS-LOGIC.md](../docs/BUSINESS-LOGIC.md).

## Data and API dependencies

Use the entity definitions in [DATABASE.md](../docs/DATABASE.md) and the Jobs section of [API.md](../docs/API.md).

## Acceptance criteria

Status remains visible after browser restart. Simulated failure during a shell stage, followed by retry, reuses compatible work. Duplicate dispatch yields one scene. A complete fixture publishes and opens as an empty shell ready for catalog placement. Quota and consent tests observe no unauthorized calls. See T-03, T-04, T-05, T-06 in [TEST-PLAN.md](../plans/TEST-PLAN.md).

## Related specifications

- [Projects and uploads](projects-and-uploads.md)
- [Scene editor](scene-editor.md)
- [Business rules](../docs/BUSINESS-LOGIC.md)
- [Security](../docs/SECURITY.md)
