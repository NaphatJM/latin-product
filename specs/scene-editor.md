# Scene Editor

## Overview and business objective

Let users refine a generated room and return to their saved work. The requirements are FR-005, FR-006, NFR-006. See [SPEC.md](../SPEC.md).

## Actors, permissions and preconditions

Owner can load and save. Active users can browse the approved catalog. A complete scene has been published, or a manifest fixture is available during PoC.

## Main workflow

Load manifest and assets. Inspect or select an object, move/rotate/scale it, add an approved asset or remove furniture. Undo and redo edits in session. Save against the loaded revision, then reopen.

## Alternative workflows

Keyboard-accessible object list and transform inputs provide essential actions outside the canvas. A delayed or expired asset URL can be renewed through an authorized request. A stale save keeps the local draft and offers reload or deliberate reapplication.

## Inputs, outputs and validation

Input is a typed manifest, catalog IDs and validated object list. Output is a new immutable revision. Use stable IDs and finite vectors. Preserve the room shell and calibration flag. Treat selection, viewport and undo stack as session state. Group a transform gesture into one undo operation.

## Business logic, errors and edge cases

Reject inaccessible assets, duplicate IDs and invalid transforms. A save in flight cannot clear dirty state for newer edits. Surface network and render errors with accessible text. Never imply nominal metres are room measurements. Apply the relevant invariants in [BUSINESS-LOGIC.md](../docs/BUSINESS-LOGIC.md).

## Data and API dependencies

Use the entity definitions in [DATABASE.md](../docs/DATABASE.md) and the Scenes and assets section of [API.md](../docs/API.md).

## Acceptance criteria

Every editor action works on a fixture and is keyboard operable through controls where applicable. Saved transforms survive reload. Concurrent clients get one winner and one recoverable conflict. The approved scene budget is tested on the target browser matrix. See T-07 in [TEST-PLAN.md](../plans/TEST-PLAN.md).

## Related specifications

- [Reconstruction jobs](reconstruction-jobs.md)
- [GLB export](glb-export.md)
