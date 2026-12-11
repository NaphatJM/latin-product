# Projects And Uploads

## Overview and business objective

Let users organize private rooms and submit safe media for reconstruction. The requirements are FR-002, NFR-007. See [SPEC.md](../SPEC.md).

## Actors, permissions and preconditions

Only an active owner can list or read the project and finalize its uploads. An active session exists and upload limits are configured.

## Main workflow

Create project, request scoped upload, transfer one photo to staging, finalize to verify and receive an immutable asset ID. Submit that ID to reconstruction.

## Alternative workflows

If upload expires, create a new session. Repeating successful finalization returns the same asset. A project without a scene remains visible.

## Inputs, outputs and validation

Accept project name and declared media type/bytes. Verify decoded JPEG, PNG or WebP, actual byte and pixel limits, and checksum. Bind staging and verified keys to project. Store Project, UploadSession and Asset records.

## Business logic, errors and edge cases

Reject malformed data, unsupported type, corrupt bytes and limit violations. A file still uploading cannot start a job. Cleanup checks references before removal. Apply the relevant invariants in [BUSINESS-LOGIC.md](../docs/BUSINESS-LOGIC.md).

## Data and API dependencies

Use the entity definitions in [DATABASE.md](../docs/DATABASE.md) and the Projects and uploads section of [API.md](../docs/API.md).

## Acceptance criteria

A valid image produces one verified asset. Mismatched type, zero bytes, corrupt and oversized fixtures never reach the worker. Another account cannot finalize or download the upload. See T-02 in [TEST-PLAN.md](../plans/TEST-PLAN.md).

## Related specifications

- [Authentication](authentication.md)
- [Reconstruction jobs](reconstruction-jobs.md)
