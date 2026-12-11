# Scene Editor

## Overview and business objective

Let users arrange real products in an empty or templated room and return to saved work. The requirements are FR-005, FR-006, NFR-006. See [SPEC.md](../SPEC.md).

## Actors, permissions and preconditions

Owner can load and save. Active users can browse the approved catalog. A valid scene is available from manual creation, photo reconstruction, or a copied template.

## Main workflow

Load manifest and assets. Inspect or select an object, move or rotate it, drag in a catalog product, or remove an instance. Placed products keep the variant’s recorded dimensions. Undo and redo edits in session. Save against the loaded revision, then reopen.

## Alternative workflows

Keyboard-accessible object list and transform inputs provide essential actions outside the canvas. A delayed or expired asset URL can be renewed through an authorized request. A stale save keeps the local draft and offers reload or deliberate reapplication.

## Inputs, outputs and validation

Input is a typed manifest, catalog product and asset references and a validated object list. Output is a new immutable revision. Use stable IDs and finite vectors. Preserve the room shell and calibration flag. Treat selection, viewport and undo stack as session state. Group a transform gesture into one undo operation.

## Business logic, errors and edge cases

Reject inaccessible assets, duplicate IDs and invalid transforms. A save in flight cannot clear dirty state for newer edits. Surface network and render errors with accessible text. Never imply nominal metres are room measurements. Apply the relevant invariants in [BUSINESS-LOGIC.md](../docs/BUSINESS-LOGIC.md).

## Data and API dependencies

Use the entity definitions in [DATABASE.md](../docs/DATABASE.md) and the Scenes and assets section of [API.md](../docs/API.md).

See the proposed [scene persistence design](../plans/SCENE-PERSISTENCE-DESIGN.md) for browser state, revision writes, authorized asset delivery and reopen behavior.

## Acceptance criteria

Manual, reconstructed and template-based scenes can all load and accept new catalog items. Every editor action works on a fixture and is keyboard operable through controls where applicable. Saved transforms survive reload. Concurrent clients get one winner and one recoverable conflict. The approved scene budget is tested on the target browser matrix. See T-07 in [TEST-PLAN.md](../plans/TEST-PLAN.md).

## Related specifications

- [Reconstruction jobs](reconstruction-jobs.md)
- [Catalog and templates](catalog-and-templates.md)
- [Sharing](sharing.md)
