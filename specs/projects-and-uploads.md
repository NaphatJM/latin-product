# Projects And Uploads

## Overview and business objective

Let users organize private room designs, create dimensioned rooms, and submit safe media for reconstruction. The requirements are FR-002, FR-008, NFR-007. See [SPEC.md](../SPEC.md).

## Actors, permissions and preconditions

Only an active owner can list or read the project and finalize its uploads. A valid app session is required and upload limits are configured.

## Main workflow

Each project holds one room design. Start a manual scene by choosing a shape and entering its dimensions. The PoC exercises rectangular and L-shaped fixtures. A user can also start from a team or shared template, or request a scoped upload for one room photo, finalize it and send the verified asset to reconstruction.

## Alternative workflows

If upload expires, create a new session. Repeating successful finalization returns the same asset. A project without a scene remains visible.

## Inputs, outputs and validation

Accept project name, shape and dimensions for manual start, or declared media type/bytes for uploads. Validate positive dimensions and supported geometry. Opening placement, additional shapes and photo scale calibration are subject to OQ-006. Verify decoded JPEG, PNG or WebP, actual byte and pixel limits, and checksum. Bind staging and verified keys to project. Store Project, UploadSession and Asset records.

## Business logic, errors and edge cases

Reject malformed data, unsupported type, corrupt bytes and limit violations. A file still uploading cannot start a job. Cleanup checks references before removal. Apply the relevant invariants in [BUSINESS-LOGIC.md](../docs/BUSINESS-LOGIC.md).

## Data and API dependencies

Use the entity definitions in [DATABASE.md](../docs/DATABASE.md) and the Projects and uploads section of [API.md](../docs/API.md).

## Acceptance criteria

A valid image produces one verified asset. Mismatched type, zero bytes, corrupt and oversized fixtures never reach the worker. Another account cannot finalize or download the upload. An authenticated user can open a manually created empty room without an upload or job, and its dimensions survive reload. See T-02 and T-11 in [TEST-PLAN.md](../plans/TEST-PLAN.md).

## Related specifications

- [Authentication](authentication.md)
- [Reconstruction jobs](reconstruction-jobs.md)
