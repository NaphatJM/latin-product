# Verification and traceability

For the local Compose stack, verify that `docker compose up --build -d --wait` starts healthy `frontend` and `web` services. Check the browser entry point, same-origin CSRF bootstrap, worker queue registrations and private MinIO access. Open the Furniture MVP from the home page and verify that the room and five furniture models load, and that an edited layout reopens after Save and reload. Run the backend suite using `compose.backend.yml`.

Run unit checks for validators, transform serialization, state transitions, quota decisions and revision compare-and-swap. Run integration cases on PostgreSQL, Redis and private object storage with duplicate delivery and controlled clock/failure fixtures. Use adapter doubles for repeatable CI. Run approved live-provider and GPU measurements separately with authorized fixtures. Browser tests include interaction, keyboard, status and accessibility. Demo acceptance uses the approved profile, limits and browser matrix and records build, fixture, result and owner.

The full local backend suite passed 122 tests and 6 subtests on Docker Compose using a freshly created PostgreSQL test database. Coverage includes private MinIO upload and artifact download, Mock Photo through Redis and a Celery worker, separate queue routing, duplicate and expired job delivery, source expiration and cleanup, concurrent scene saves, restoration of pinned object identity, share and asset-grant revocation, log redaction, GLB validation, checkout replay, and the OpenAPI session and CSRF contract. A scratch migration preserved an existing scene object binding. A PostgreSQL scratch restore confirmed the archived fixture digest. Browser and hosted acceptance remain open.

## Cases

TASK-03 was closed at the owner's direction with full T-01 still pending. The first local Google sign-in created an identity. Controlled tests verify concurrent callbacks against PostgreSQL, expiry, deactivation, authenticated logout and cross-account denial for private resources. Verify returning live Google sign-in, hosted shared-IP load and trusted proxy handling during the release checks. See [TASKS.md](TASKS.md) and [AUTH-COMPLETION-DESIGN.md](AUTH-COMPLETION-DESIGN.md).

| ID | Layer | Procedure | Pass condition |
| --- | --- | --- | --- |
| T-01 | API / security | Sign in twice with one Google identity and once with another. Reject invalid or replayed callbacks. Exercise logout, session expiry, account deactivation, cross-account list/ID/URL operations and CSRF-less writes. | Repeat sign-in resolves the same local user. Callback failures create no account or session. Logout and expiry deny private access. Deactivation denies the next private request. Cross-account accesses return 404 or scoped lists. |
| T-02 | Integration / security | Use a good image, forged content type, corrupt bytes, oversized pixels and bytes, expired upload URL and concurrent finalization. Test staging cleanup against retained references. | Only valid content becomes an asset. Replays return the same verified ID. Cleanup preserves referenced content. |
| T-03 | Integration / acceptance | Run an authorized representative input. Reopen browser while pending. Validate all outputs and simulate an incomplete shell. | Durable job state remains observable. A validated empty shell publishes one scene. Incomplete outputs fail and preserve the prior scene. |
| T-04 | Integration / concurrency | Duplicate dispatch and replay submission. Kill worker mid-stage and during validation. Race cancellation and publication. Retry with matching then changed checkpoint metadata. | No duplicate scene or stale-worker commit. Only valid compatible checkpoints are reused. Cancellation winner prevents publication. |
| T-05 | Security / provider contract | Exercise authorized fixtures, denied or missing consent, revoked permission, out-of-scope fallback, quota exhaustion and log inspection. | Only approved calls cross the boundary and only eligible fixtures/data are sent. Paid route remains disabled. Errors and logs contain no secrets or private payloads. |
| T-06 | Hardware / operations | Benchmark required stages and full rooms using representative fixtures. Capture peak VRAM/RAM, duration, quota and queue wait. Review license, schema and account evidence. | Measured workload satisfies approved budgets or is blocked pending an approved alternative. Telemetry supports investigation. |
| T-07 | Unit / UI / API | Exercise transforms, stable IDs, catalog add/remove, undo/redo, keyboard controls, accessible status and performance. Save, reopen and race two clients. | Geometry is preserved on reload. One stale save conflicts and retains draft. Accessible controls and limits pass on approved browsers. |
| T-08 | Deferred integration / viewer | Export a saved revision, modify the scene while packaging and open output in the target viewer. Test repeated requests, failed asset loading and unauthorized download. | GLB matches the requested revision and licensed expected materials/nodes/transforms. Duplicate requests share a record. Failed or foreign downloads issue no URL. |
| T-09 | End-to-end / demo acceptance | Start one room manually and one from an authorized fixture. Arrange and save products. Publish a layout, open it as a guest, copy after sign-in and complete a multi-shop demo checkout. | Both entry paths reach the editor. Approximate photo scale is visible. Guest access and ownership rules hold. The demo shows one simulated confirmation. Contract tests match OpenAPI. |
| T-10 | Operational acceptance | Restore a database and matching artifact backup. Simulate broker interruption, GPU disconnect and lifecycle cleanup. Review logs and private access boundaries. | Service resumes safely with valid references, no unintended provider traffic and a documented recovery and rollback result. |
| T-11 | UI / API | Create a rectangular and an L-shaped room from dimensions, reopen, and try invalid geometry and unauthorized creation. | Valid dimensions survive reload. Invalid inputs create no scene. Neither valid manual path requires an upload or job. |
| T-12 | UI / catalog | Browse by style and category. Place products from several sellers, verify real recorded dimensions and quantities, and open an online product URL and a local contact. | Products appear at catalog dimensions. The list resolves each variant to an approved source or contact. |
| T-13 | UI / security | Start from a starter template, publish a layout and a user template, produce an image, open guest links and try editing or copying while signed out. Then sign in, copy, edit, save and revoke the original share. | Guests see the pinned design and product list. Copy/edit require sign-in. Copies are private and independent. Unshared revisions and private photos stay private. Revoked links stop resolving. |
| T-14 | API / UI | Try cart and checkout as a guest. Sign in and checkout items from multiple sellers. Replay confirmation, exercise an invalid cart, and follow a direct seller link. | Cart and checkout require sign-in. The demo confirms one combined total once per attempt. Invalid checkout preserves the cart without a confirmation. There is no real charge, supplier order or tracking record for direct purchases. |

## Requirement traceability

Component names refer to [ARCHITECTURE.md](../ARCHITECTURE.md). Entity and route families refer to [DATABASE.md](../docs/DATABASE.md) and [API.md](../docs/API.md). Business rule IDs are defined in [BUSINESS-LOGIC.md](../docs/BUSINESS-LOGIC.md). Tasks link to feature specs and additional verification cases in [TASKS.md](TASKS.md).

| Requirement | Feature | Component | Data | API family | Task | Test |
| --- | --- | --- | --- | --- | --- | --- |
| FR-001 | [authentication](../specs/authentication.md) | Accounts | User | Auth | TASK-03, TASK-12 | T-01, T-13 |
| FR-002 | [projects-and-uploads](../specs/projects-and-uploads.md) | Projects / Assets | Project, UploadSession, Asset | Projects and uploads | TASK-04 | T-02 |
| FR-003 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | Jobs | Job, JobStage, DispatchOutbox | Jobs | TASK-05 | T-03, T-04 |
| FR-004 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | Mock worker / GPU worker / Jobs | JobStage, Asset, Scene | Jobs | TASK-05, TASK-06 | T-03 |
| FR-005 | [scene-editor](../specs/scene-editor.md) | Browser editor | Scene, Asset | Scenes | TASK-07 | T-07 |
| FR-006 | [scene-editor](../specs/scene-editor.md) | Scenes | Scene, SceneRevision | Scenes | TASK-07 | T-07 |
| FR-007 (deferred) | [glb-export](../specs/glb-export.md) | Deferred export worker | Export, SceneRevision, Asset | GLB exports (deferred) | TASK-08 | T-08 |
| FR-008 | [projects-and-uploads](../specs/projects-and-uploads.md) | Projects / Assets | Project, Scene, SceneRevision | Projects and uploads | TASK-04 | T-11 |
| FR-009 | [catalog-and-templates](../specs/catalog-and-templates.md) | Catalog and templates | ProductVariant, ProductSource, Asset | Catalog, templates and sharing | TASK-11 | T-12 |
| FR-010 | [catalog-and-templates](../specs/catalog-and-templates.md) | Catalog and templates / Sharing | Template, SharePublication, SceneRevision | Catalog, templates and sharing | TASK-12 | T-13 |
| FR-011 | [sharing](../specs/sharing.md) | Sharing | SharePublication, SceneRevision | Catalog, templates and sharing | TASK-12 | T-13 |
| FR-012 | [mock-checkout](../specs/mock-checkout.md) | Cart and checkout demo | Cart, CartItem, MockCheckout | Cart and simulated checkout | TASK-13 | T-14 |
| NFR-001 | [authentication](../specs/authentication.md) | All API modules | User, Project | Auth and all private operations | TASK-03 | T-01 |
| NFR-002 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | Provider adapters / Assets | ConsentRecord, JobStage | Jobs | TASK-06 | T-05 |
| NFR-003 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | Jobs / GPU worker | Job, JobStage, DispatchOutbox | Jobs | TASK-05, TASK-06 | T-04 |
| NFR-004 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | Provider adapters / Jobs | Job, JobStage | Jobs | TASK-06 | T-05 |
| NFR-005 | [reconstruction-jobs](../specs/reconstruction-jobs.md) | GPU worker / operations | JobStage | Jobs | TASK-01, TASK-06 | T-06 |
| NFR-006 | [scene-editor](../specs/scene-editor.md) | Browser editor | — | Scenes | TASK-02, TASK-07 | T-07 |
| NFR-007 | [projects-and-uploads](../specs/projects-and-uploads.md) | Assets / operations | UploadSession, Asset, SceneRevision | Projects and uploads | TASK-04, TASK-10, TASK-12 | T-02, T-10, T-13 |

T-09 and T-10 cover system acceptance and operational readiness. A blocked live test needs a recorded dependency, owner and retest condition before demo acceptance. Report memory and latency measurements with environment, fixture and configuration details.
