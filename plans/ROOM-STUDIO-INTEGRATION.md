# Room Studio and product integration

This proposal compares the current product contracts with the Room Studio source supplied by the AI team at `D:/YWC/vault/room-simulator-source/room-simulator`. Findings come from reading the browser source, inspecting the supplied GLB and testing the standalone prototype in Chromium.

## Findings from Room Studio

- Room Studio is an offline frontend prototype. `app.js` reads the embedded GLB from `model-data.js` and renders it with WebGL2 or a Canvas fallback. It supports selection, transforms, camera controls and undo. The reviewed source has no photo submission, inference, backend integration or upload API.
- Export writes `room-studio-layout-v1` JSON with existing node IDs, asset labels and local transforms. The inspector displays XYZ Euler degrees, export includes XYZ radians and a quaternion, and import uses the quaternion. Import requires compatible IDs and the same root count. The export is a layout snapshot for the supplied model. It leaves the GLB bytes intact.
- `room.glb` is 362,868 bytes and matches the embedded bytes and the SHA-256 in `model-inventory.json`. Its 11 scene roots include five room shell roots, two windows, two coverings, lights and a bed. The bed is an independent root named `Bed_01` with 17 mesh nodes. Hiding it in the viewer changes visibility for that session. Preparing an empty candidate requires excluding the bed in the published geometry and reviewing which other fixture categories belong in the shell.
- The bundle contains no paired input photo or project Scene v1 manifest. The offline viewer shows that a supplied GLB can be manipulated in a browser. The production loader still needs to confirm loading, coordinate alignment, scale metadata and conformance for the actual fixture.

## Runtime and persistence

The browser renders the room, handles camera and object interactions, and displays job status. A manual room can render from its saved footprint, height and openings. A photo room needs a prepared shell for Mock Photo or a generated shell from the separate Real AI pipeline. In both cases the application backend authorizes access and provides the versioned scene and its asset references.

| Location | Data |
| --- | --- |
| Browser session | Rendered scene, camera, selection, undo history and unsaved edits. |
| PostgreSQL project and revision | Owner, current scene pointer and immutable versioned manifest. The manifest records the room source, units, up axis, calibration flag and shell asset reference or manual dimensions. Saved furniture entries carry stable instance IDs, catalog variant and asset references, and position, rotation and scale. The initial Mock Photo revision has an empty object list. |
| PostgreSQL jobs and assets | Verified source asset ID, effective fixture or pipeline version, job state and stage, retry lineage, timestamps and sanitized error. Asset records hold storage keys, checksums, byte sizes, media types and provenance. Worker lease, fence and outbox records support recovery. |
| Private object storage | Verified photo bytes and immutable shell or other approved geometry artifacts. The API supplies expiring access URLs after checking scope. Apply the established source and staging retention to bytes, and retain assets referenced by saved scenes. |

The editor loads the manifest and authorized asset URLs by scene ID. For a saved layout it submits the base revision and object list. A stale base returns a conflict and the browser keeps its unsaved edits. The plan for revision saves is TASK-07.

## End-to-end contracts

All three project entry points converge on the same versioned scene loader. The proposed routes below use the `/api/v1` prefix and follow the current API document.

| Step | Browser | Backend and persistent references | Task and evidence |
| --- | --- | --- | --- |
| Sign in and open a project | Establish the app session, list private projects and load a project's current scene. | Django enforces session, active account, CSRF for writes and project ownership. The project stores its owner and current scene ID. | TASK-03/04, T-01 |
| Start a room | Send manual dimensions, select an approved photo fixture and poll, or copy a template. Each success opens a scene. | Manual creation saves its first revision. A photo job publishes after validation. Template copy creates an independent owned project. | TASK-02/04/05/12, T-02/03/04/07/13 |
| Render and place products | Load `GET /scenes/{id}/`, resolve asset URLs and query `GET /catalog/products/`. Keep camera, selection and undo in session. Each placed object gets an instance ID. | The scene identifies its immutable shell or manual geometry. Catalog owns variant dimensions, approved asset IDs, seller sources and fixture prices. The mesh asset and the product variant are separate references. | TASK-02/07/11, T-07/12 |
| Save and reopen | Send the object list and `base_revision` to `PATCH /scenes/{id}/`. Keep local edits if the revision conflicts. | Validate scope, catalog references and finite transforms. Append a revision and advance the scene pointer transactionally. Keep room geometry and calibration metadata. | TASK-07, T-07 |
| Share, template and copy | Publish a saved revision. For image sharing, render from the authorized view. Guests open a share link. Signed-in users can copy. | Pin the revision, derive the product list from its variant references and issue only share-authorized assets. Revoke at the share boundary. A copy has its own project and revision history. | TASK-12, T-01/13 |
| Cart and demo checkout | Add selected variant IDs and quantities. Review the cart and send its version with an idempotency key. | Resolve fixture prices and totals server-side, check cart version, and persist one demo confirmation per attempt. Opening a seller link makes no checkout request. | TASK-13, T-14 |
| Full demo and release | Exercise manual and Mock Photo journeys through save, share, copy and checkout. | Verify API compatibility, lifecycle, restore, rollout and release evidence. | TASK-09/10, T-09/10 |

```mermaid
flowchart LR
    Manual[Manual dimensions] --> Revision[Initial scene revision]
    Photo[Approved photo fixture] --> Job[Durable Mock job] --> Revision
    Template[Template copy] --> Revision
    Revision --> Editor[Browser editor]
    Catalog[Curated variants] --> Editor
    Editor --> Saved[Saved revision]
    Saved --> Share[Revision-pinned share]
    Share --> Copy[Independent project copy] --> Revision
    Editor --> Cart[Cart by variant ID]
    Catalog --> Cart
    Cart --> Confirmation[Simulated confirmation]
```

The common boundary is the scene manifest and the asset IDs it resolves. Build and verify that boundary with one manual room and one reviewed GLB through the intended product loader before coupling the editor to either a reconstruction implementation or Room Studio's local JSON. Extend the same fixture through save/reopen, share/copy and cart to catch identifier and authorization mismatches. GLB export remains the deferred TASK-08. Room Studio's JSON export can inform device-local interaction and restore tests.

The [scene persistence design](SCENE-PERSISTENCE-DESIGN.md) details how React and Three.js load, save and reopen a project with Django, PostgreSQL and private asset storage.

## Integration path

| Capability | How the application could use it | Evidence to collect |
| --- | --- | --- |
| Room Studio viewer | Integrate its viewer, controls and hierarchy into the product frontend. Load a reviewed shell through the owner-scoped API boundary where private access applies. | Verify the candidate through the integrated loader, including asset delivery through an authorized URL. |
| Supplied GLB | Use it as a geometry candidate after preparing the empty shell and pairing it with an approved source photo. Store the final GLB in private storage and put its backend asset ID in the scene manifest. | Confirm source photo mapping and usage rights, approved shell content, units and origin, approximate-scale label and checksum of the prepared artifact. |
| Layout JSON | Use it to compare transform conventions. If an import is later needed, define an explicit conversion for eligible catalog objects, resolve labels to authorized backend assets and use validated XYZ radians and stable instance IDs. | A product catalog mapping and a manifest round-trip. The initial Mock Photo scene has no placed objects, so TASK-05 can proceed without importing the layout JSON. |
| Real AI pipeline | Integrate through a server-side worker adapter once the team supplies and approves a callable pipeline. The product retains its own job ID and publishes validated output through the same scene boundary as Mock Photo. | Obtain a separate interface with submission, authentication, result schema, timeout, status and cancellation. |

## Effect on TASK-05

- **Scene v1** can use the team's sample as compatibility evidence if the editor loads it and the Web Lead records conformance. Confirm readable geometry, axes, scale, asset dependencies and the empty-shell requirement.
- **Fixture approval and submission** can use an actual versioned photo and prepared shell, with usage approval and checksums. The proposed backend contract keeps the verified project `source_asset_id` and resolves its digest to a server-approved fixture entry. Confirm that proposal against the demo's input/output pairing and the owner's decision.
- **OQ-004** can use measured queue and processing times to validate the proposed controls. TASK-05 needs values for its own Mock worker and reconciliation even if the AI demo exposes polling and timeout settings.
- **Completion** requires implementation and verification of durable submit/retry, dispatch, fenced recovery and atomic publication. Run T-03 and T-04 with the approved fixture and exercise cancellation, duplicate delivery, expired leases and incomplete output.

The repository now has a concrete GLB to discuss with the AI team. To use it in TASK-05, record team or owner approval of the paired input photo and reviewed empty shell, Web Lead conformance of the Scene v1 manifest, the verified asset-to-fixture mapping, and the local execution limits in the TASK-05 design.

## What the frontend module answers for each task

Treat Room Studio as the project's frontend module for viewing and manipulating 3D scenes. The browser behavior verified here can carry forward when its embedded model source is replaced with authorized scene and asset reads. Product feature implementation outside TASK-05 remains in its existing task.

| Task | Evidence from Room Studio | What still needs a decision or test |
| --- | --- | --- |
| TASK-01 | A concrete GLB illustrates the expected shape of a browser-consumable artifact. | Paired inputs, reproducible inference, benchmark results, licenses and provider routes. |
| TASK-02 | The tested browser renders the GLB and exposes node hierarchy, Y-up controls and editable transforms. | Scene v1 manifest, Web Lead review, manual and template fixtures, private asset loading and the target browser and performance matrix. |
| TASK-03 | The viewer can operate independently of login while the product loads data through a session-aware host. | Session bootstrap and sign-in redirects, expiry and deactivation, including separate guest share access. |
| TASK-04 | The 3D scene module exposes the rendering surface a manual preview can feed. | Map the manual footprint, height and openings from the existing API to 3D; verify rectangle and L-shape in the integrated frontend. |
| TASK-05 | The supplied GLB opens locally and its movable bed has a separate root. | Approved empty shell and paired photo, Scene v1, execution limits, queue and publication acceptance. |
| TASK-06 | The editable viewer demonstrates what a successful generated artifact needs to reach. | A callable AI pipeline with approved provider and data policy, stage outputs, benchmarks and atomic publication. |
| TASK-07 | Selection, transform inputs, undo and redo, reset and local restore have working implementations. | Convert prototype transforms at the Scene v1 boundary, load catalog assets and verify revision save, stale conflict and keyboard workflows. |
| TASK-08 | The current export handler downloads JSON transforms. | The deferred GLB deliverable requires revision-pinned packaging, validation and scoped access if approved. |
| TASK-09 | The isolated WebGL2 run provides evidence for the render and interaction portion. | OpenAPI and the complete signed-in and guest journeys with real backend responses. |
| TASK-10 | The tested prototype has a WebGL2 path and the source includes a fallback. | Deployment topology, browser coverage, authorized asset transport, restore and recovery evidence. |
| TASK-11 | The hierarchy demonstrates stable object IDs and independent display labels. | Curated variants with approved models, dimensions, license and store or shop data. Prototype node labels do not identify catalog products. |
| TASK-12 | Existing camera controls and canvas provide a basis for image rendering from a saved revision. | Template geometry conformance, immutable share projection, scoped presentation assets, guest access, copy and revocation. |
| TASK-13 | A scene object can carry a variant reference when the catalog connects. | Cart quantities and server prices, idempotent mock confirmation and checkout isolation. |

## Verification of the current workspaces

| Flow | Result |
| --- | --- |
| Room Studio standalone | Chromium used WebGL2 and loaded all 11 roots with no initialization error. Edited bed position, rotation and scale, exported `room-layout.json`, verified undo and redo, reset to the original state and restored the exact edited transforms by importing the download. A mismatched import was rejected and left the edited state intact. |
| PRODUCT backend | The current backend test image ran 94 tests and 6 subtests successfully on the Compose stack. Coverage includes manual rooms and ownership, verified uploads, job detail, list and cancellation, outbox replay, and concurrent submission and worker claims on PostgreSQL. Production 3D editor acceptance remains outstanding. |
| Manual preview and scene reads | The current product has a 2D browser floor-plan preview and an owner-scoped scene read. The scene response currently uses an empty `asset_urls` map. The product loader for a private GLB and the revision save endpoint are pending. |
| Mock Photo end to end | No submission or retry route is registered. Durable dispatch, recovery and atomically publishing the approved room remain TASK-05 work. The supplied model was exercised only through the prototype's embedded GLB. |
| Catalog through checkout | No catalog, template, share or cart routes are registered in the scaffold. The integration contracts and test ownership above define these follow-on checks. |

See [TASK-05 design](TASK-05-DESIGN.md), [scene editor](../specs/scene-editor.md), [API](../docs/API.md#scenes-and-assets) and [database](../docs/DATABASE.md).
