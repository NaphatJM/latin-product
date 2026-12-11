# Serving, saving and reopening a room design

This is a proposed implementation design for TASK-07 and the shared Scene v1 boundary. It applies to the React editor and its Room Studio Three.js viewport. It reuses the existing project, scene and revision structure. The manual room path is sufficient to design and exercise this contract before the AI team supplies a photo shell. The photo path and template copies must pass the same loader contract before shared Scene v1 acceptance.

## Source of truth

| Layer | Data and responsibility |
| --- | --- |
| React editor | The loaded manifest and revision, a working copy of the placed objects, pending saves and errors. Selection, camera, visibility controls and undo history live in the editing session. Every editable instance has a stable UUID, including two instances of the same product. |
| Three.js viewport | Derives the room and the rendered object graph from the manifest and working copy. Converts editor input to the contract's local transforms. Groups one drag gesture into one undo operation. Meshes, buffers, renderer state and Three.js object IDs stay in the viewport. |
| Django API and services | Authorize project access and validate save payloads. Resolve catalog references and signed asset URLs. Within a database transaction, append a validated scene revision and advance its current revision pointer. |
| PostgreSQL | Stores ownership, current pointers, complete immutable scene snapshots and references to the assets in each snapshot. Catalog owns variant dimensions, supplier data and approved model identity. |
| Private object storage | Stores the immutable GLB bytes for shells and products and verified source media under its own lifecycle. Scene snapshots carry asset IDs. Responses carry temporary download URLs. |

React saves domain data rather than a serialized Three.js scene. Room Studio's embedded GLB and local layout JSON are useful for testing the viewport. The integrated version takes the authorized manifest as its input and produces object edits in the application's wire format.

## Storage model

| Record | Stored fields used by this flow |
| --- | --- |
| `Project` | Owner, name, current scene ID and update timestamp. Used for the user's project list and reopening. |
| `Scene` | Project ID, current revision number and optional producing job ID. Manual rooms have no producing job. |
| `SceneRevision` | Unique `(scene_id, revision)`, schema version, complete JSONB manifest, creator and creation time. Room data records source and calibration, plus dimensions and openings for a manual room or a pinned shell asset for a photo room. The object array stores stable instance IDs, product variant IDs, pinned model asset IDs and transforms. |
| `SceneRevisionAsset` | Proposed derived index with unique `(scene_revision_id, asset_id)` and a lookup index on asset ID. The transaction that inserts a revision writes the deduplicated shell and model references here. It supports scoped asset access and prevents cleanup of referenced geometry. Existing manual revisions without asset references remain readable. |
| `Asset` | Immutable ID, storage key, byte size, checksum, media type and provenance. Project shells use project scope. Catalog models require an approved catalog reference once TASK-11 establishes that contract. |

Complete snapshots let the backend open any saved revision directly and let a share point to a fixed revision. Moving a chair creates a new JSON snapshot and references the same GLB. A later catalog model update leaves an existing saved instance pinned to its recorded asset. Keep the source photo separate from revision dependencies so reopening still works after the applicable source-photo retention period.

## Load and reopen

1. React lists the user's projects or opens `GET /api/v1/projects/{id}/` to get `current_scene_id`. A project without a scene shows its start options or pending job status.
2. React calls `GET /api/v1/scenes/{id}/`. Django checks the active account and parent project, reads a single published revision, and returns `{manifest, asset_urls}` for the assets in that revision. Responses containing private assets or signed URLs should use private, no-store caching. Backend authorization applies when issuing or renewing each URL.
3. React hydrates its saved baseline and working copy with the returned revision. Three.js builds manual geometry from the stored footprint or loads the referenced shell and loads furniture models by asset ID. Use Y-up, metres and XYZ Euler radians at the contract boundary. UI controls can display degrees and convert them before saving. Approximate photo scale remains visible in the editor.
4. When an asset URL expires, request a fresh one through `GET /api/v1/assets/{id}/download/` and retry that asset load. Keep the manifest and its revision stable during URL renewal. A fresh session opening the project fetches the latest saved revision and fresh URLs, without rerunning the reconstruction job.

## Save and resume

The client sends the full editable object array with the saved revision number. The room, calibration, revision metadata and derived catalog details remain server-managed. The following example moves an existing instance from revision 4.

~~~http
PATCH /api/v1/scenes/10000000-0000-4000-8000-000000000001/
Content-Type: application/json
X-CSRFToken: <same-origin CSRF token>

{
  "base_revision": 4,
  "objects": [
    {
      "id": "20000000-0000-4000-8000-000000000001",
      "name": "Chair",
      "category": "furniture",
      "product_variant_id": "30000000-0000-4000-8000-000000000001",
      "asset_id": "40000000-0000-4000-8000-000000000001",
      "transform": {
        "position": [1.2, 0, -0.8],
        "rotation": [0, 1.5707963267948966, 0],
        "scale": [1, 1, 1]
      }
    }
  ]
}
~~~

The API serializer checks UUIDs, unique instance IDs, finite three-component vectors, positive scale and the supported scene limits. The service checks that variant and asset references are authorized and consistent. It uses catalog metadata to validate or derive name, category and dimensions. The server preserves the room from the base revision and keeps existing instance asset identities intact. The proposed scope of scaling controls needs review if scaling can alter the displayed physical footprint of a catalog item.

The service locks the project and then the scene, rechecks ownership and compares the current revision with `base_revision`. If they match, it inserts the next complete snapshot and reference rows, advances the scene pointer, updates the project timestamp and returns the canonical manifest after commit. If they differ, it returns `409 revision_conflict` with the current revision. Two browser tabs saving revision 4 concurrently therefore get one revision 5 and one conflict.

React tracks which working copy was sent. If the user moves something else while saving, a successful response advances the saved baseline and keeps the newer local edits dirty. On a conflict, keep the working copy and let the user reload or deliberately reapply changes to the latest server version. On a timeout, fetch the latest manifest and compare its canonical object state with the submitted state before retrying or asking the user to resolve the difference.

For this PoC design, reopening restores the latest successful save. The viewport starts with its default camera and the current session starts a fresh undo history. Persisting unsubmitted edits across browser restarts would require a separate draft policy, including account and scene scoping on shared devices.

## Delivery and verification

The current Django scaffold already creates and reads manual scene revisions. Its scene response currently has an empty `asset_urls` map. Revision saves, derived revision-to-asset references and the integrated GLB loader are still proposed. Start verification with a rectangular or L-shaped manual room and a controlled placeable model, then exercise the same contract with an approved photo shell and a template copy.

| Case | Expected result |
| --- | --- |
| Save and reopen in a new authenticated browser session | Same scene, instance IDs, rotations and positions. Downloads use fresh URLs. |
| Two independent PostgreSQL save transactions based on one revision | One new revision, one conflict, consistent reference rows and scene pointer. |
| Save followed by a newer edit before the response | The newer edit remains dirty and can be saved against the updated revision. |
| Duplicate instance ID, invalid vector, unknown or mismatched variant/model, cross-account asset | Save rejected without changing the current revision or reference index. |
| Expired asset URL and source photo after retention expiry | Owner can renew the saved layout's asset URL and render the same shell. No source-photo bytes are needed to reopen. |
| Catalog model change and a revision-pinned share | Existing revision keeps its pinned asset. A later private save leaves the shared revision unchanged. |

See [scene editor](../specs/scene-editor.md), [API](../docs/API.md#scenes-and-assets), [database](../docs/DATABASE.md), [security](../docs/SECURITY.md), [Room Studio integration](ROOM-STUDIO-INTEGRATION.md) and [T-07](TEST-PLAN.md).
