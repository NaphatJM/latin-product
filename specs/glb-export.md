# GLB Export

Status: deferred candidate (FR-007, OQ-007). The PoC shares a rendered image and a browser link under [sharing](sharing.md). This specification records a possible owner-only download feature.

## Overview and business objective

Provide a portable GLB of an exact saved layout. The requirements are FR-007. See [SPEC.md](../SPEC.md).

## Actors, permissions and preconditions

Only the scene owner can request, inspect or download an export. A saved revision exists. Its required GLB assets are available.

## Main workflow

Request export for a selected saved revision, monitor status and download when ready. CPU worker loads the pinned revision, assembles and validates GLB, then records the output asset.

## Alternative workflows

Repeated requests return the same export record. Expired download URLs can be reissued after access checks. Saving later edits leaves the pinned export unchanged.

## Inputs, outputs and validation

Input is positive revision and glb format. Output is a versioned export record and a scoped temporary download URL when ready. Preserve required materials, hierarchy and transforms within approved fixture tolerance.

## Business logic, errors and edge cases

A missing asset, incompatible material or validation failure produces a sanitized failed export. An unfinished export has no download URL. Failed packaging never changes the scene revision. Apply the relevant invariants in [BUSINESS-LOGIC.md](../docs/BUSINESS-LOGIC.md).

## Data and API dependencies

Use the entity definitions in [DATABASE.md](../docs/DATABASE.md) and the Exports section of [API.md](../docs/API.md).

## Acceptance criteria

Export revision 1 while revision 2 changes a transform. Reopen the GLB in the browser loader and approved target viewer and compare geometry, materials, node identity and transforms with revision 1. A second user receives no URL. See deferred case T-08 in [TEST-PLAN.md](../plans/TEST-PLAN.md).

## Related specifications

- [Scene editor](scene-editor.md)
- [Database](../docs/DATABASE.md)
- [API](../docs/API.md)
