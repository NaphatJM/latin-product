# Reconstruction Jobs

## Overview and business objective

Produce a complete editable first draft and recover work without repeating validated inference. The requirements are FR-003, FR-004, NFR-002, NFR-003, NFR-004, NFR-005. See [SPEC.md](../SPEC.md).

## Actors, permissions and preconditions

Owner can submit, poll, cancel and retry. A service worker may claim and process assigned jobs. Only authorized operators approve routes. Verified owned image, approved pipeline profile and configured execution limits. External calls require authorized PoC data or an approved pilot provider and recorded consent.

## Main workflow

Persist job and outbox. Segment and freeze required objects. Complete object crops and room image, generate meshes, estimate camera and geometry, assemble and normalize. Validate and publish the room and each required object atomically.

## Alternative workflows

Recover supported transient failures within budget. Wait for a provider when policy allows, or fail at the deadline. Cancellation stops at a safe boundary. User retry creates a linked job and uses compatible validated checkpoints.

## Inputs, outputs and validation

Input is verified source asset and effective profile, plus consent when needed. Output is job status and scene ID only after publication. Store Job, JobStage, DispatchOutbox, ConsentRecord and Asset data. Worker normalizes immutable GLBs and validates IDs, geometry, textures and transforms against manifest v1.

## Business logic, errors and edge cases

One required object missing or invalid means failure after authorized recovery is exhausted. A failed new job preserves the prior scene. Duplicate messages, expired leases and cancel/publication races must respect fenced state. Denied consent, unavailable provider or exhausted free quota cannot trigger unauthorized calls. Apply the relevant invariants in [BUSINESS-LOGIC.md](../docs/BUSINESS-LOGIC.md).

## Data and API dependencies

Use the entity definitions in [DATABASE.md](../docs/DATABASE.md) and the Jobs section of [API.md](../docs/API.md).

## Acceptance criteria

Status remains visible after browser restart. Simulated loss on one object, followed by retry, reuses compatible work. Duplicate dispatch yields one scene. A complete fixture publishes and opens. Quota and consent tests observe no unauthorized calls. See T-03, T-04, T-05, T-06 in [TEST-PLAN.md](../plans/TEST-PLAN.md).

## Related specifications

- [Projects and uploads](projects-and-uploads.md)
- [Scene editor](scene-editor.md)
- [Business rules](../docs/BUSINESS-LOGIC.md)
- [Security](../docs/SECURITY.md)
